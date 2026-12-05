from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.services import audit
from apps.crm.models import CallLog
from apps.crm.selectors import calls_queryset
from apps.crm.serializers import CallLogSerializer, TimelineItemSerializer
from apps.crm.timeline import customer_timeline
from apps.customers.models import Customer
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole

CUSTOMER_ROLES = [ADMIN, BILLING, SUPPORT]  # same as the customer API


class CallLogViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Call log (never edited). `done` marks the caller's own follow-up as handled.
    Filters: `?customer=<public_id>`, `?follow_up=due` (my follow-ups due by end of today)."""

    serializer_class = CallLogSerializer
    permission_classes = [HasRole]
    allowed_roles = CUSTOMER_ROLES
    lookup_field = "public_id"

    def get_queryset(self):
        return calls_queryset(self.request.query_params, self.request.user)

    def perform_create(self, serializer):
        fu = serializer.validated_data.get("follow_up_at")
        if fu is not None and fu < timezone.now():
            raise ValidationError({"follow_up_at": "must be in the future"})
        call = serializer.save(created_by=self.request.user)
        audit(self.request.user, "create", "call", call.public_id, {"direction": call.direction})

    @extend_schema(request=None, responses=CallLogSerializer)
    @action(detail=True, methods=["post"])
    def done(self, request, public_id=None):
        call = get_object_or_404(CallLog, public_id=public_id)
        user = request.user
        if call.created_by_id != user.pk and not (
            user.is_superuser or user.roles.filter(name=ADMIN).exists()
        ):
            return Response({"detail": "only the caller or an admin can close it"}, status=403)
        if call.follow_up_at is None:
            return Response({"detail": "no follow-up on this call"}, status=409)
        if call.follow_up_done_at is None:
            call.follow_up_done_at = timezone.now()
            call.save(update_fields=["follow_up_done_at", "updated_at"])
            audit(request.user, "follow_up_done", "call", call.public_id, {})
        return Response(self.get_serializer(call).data)


class CustomerTimelineView(APIView):
    permission_classes = [HasRole]
    allowed_roles = CUSTOMER_ROLES

    @extend_schema(
        parameters=[
            OpenApiParameter("before", str, description="ISO time; items strictly older"),
        ],
        responses=TimelineItemSerializer(many=True),
    )
    def get(self, request, public_id):
        customer = get_object_or_404(Customer, public_id=public_id, deleted_at__isnull=True)
        before = None
        if request.query_params.get("before"):
            from django.utils.dateparse import parse_datetime

            before = parse_datetime(request.query_params["before"])
            if before is None:
                raise ValidationError({"before": "not an ISO datetime"})
        items = customer_timeline(customer, before=before)
        return Response(TimelineItemSerializer(items, many=True).data)
