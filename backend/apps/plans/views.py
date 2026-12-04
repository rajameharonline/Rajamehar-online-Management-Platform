from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.plans.models import Plan
from apps.plans.serializers import PlanPriceSerializer, PlanSerializer
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


class PlanViewSet(viewsets.ModelViewSet):
    queryset = (
        Plan.objects.filter(deleted_at__isnull=True).prefetch_related("prices").order_by("id")
    )
    serializer_class = PlanSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])

    @action(detail=True, methods=["post"])
    def prices(self, request, pk=None):
        """Add a new price version; history is never edited."""
        plan = self.get_object()
        ser = PlanPriceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(plan=plan)
        return Response(ser.data, status=201)
