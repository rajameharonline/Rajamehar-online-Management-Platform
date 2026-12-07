from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.services import audit
from apps.notifications.models import Message
from apps.notifications.selectors import messages_queryset
from apps.notifications.serializers import MessageSerializer
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


@extend_schema(
    parameters=[
        OpenApiParameter(p, str)
        for p in ("status", "channel", "template", "customer", "audience", "search")
    ]
)
class MessageViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Outgoing message log (customer notices + staff alerts). Failed rows = dead letter."""

    serializer_class = MessageSerializer
    permission_classes = [HasRole]

    @property
    def allowed_roles(self):
        return [ADMIN] if self.action == "retry" else [ADMIN, BILLING, SUPPORT]

    def get_queryset(self):
        return messages_queryset(self.request.query_params)

    @extend_schema(request=None, responses=MessageSerializer)
    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        from apps.notifications.tasks import send_message_task

        with transaction.atomic():
            msg = Message.objects.select_for_update().filter(pk=pk).first()
            if msg is None:
                return Response(status=status.HTTP_404_NOT_FOUND)
            if msg.status != Message.Status.FAILED:
                return Response(
                    {"detail": "only a failed message can be retried"},
                    status=status.HTTP_409_CONFLICT,
                )
            msg.status = Message.Status.QUEUED
            msg.save(update_fields=["status", "updated_at"])
            audit(request.user, "retry", "message", msg.pk, {"channel": msg.channel})
            transaction.on_commit(lambda: send_message_task.delay(msg.pk))
        return Response(MessageSerializer(msg).data)
