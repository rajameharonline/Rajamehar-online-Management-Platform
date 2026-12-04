from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.services import audit
from apps.plans.models import Plan
from apps.plans.serializers import PlanPriceSerializer, PlanSerializer
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


class PlanViewSet(AuditedMixin, viewsets.ModelViewSet):
    queryset = (
        Plan.objects.filter(deleted_at__isnull=True).prefetch_related("prices").order_by("id")
    )
    serializer_class = PlanSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]
    entity = "plan"

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
        self.audit_delete(instance)

    @action(detail=True, methods=["post"])
    def prices(self, request, pk=None):
        """Add a new price version; history is never edited."""
        plan = self.get_object()
        ser = PlanPriceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        price = ser.save(plan=plan)
        audit(
            request.user,
            "add_price",
            "plan",
            plan.pk,
            {"price": str(price.price), "effective_from": str(price.effective_from)},
        )
        return Response(ser.data, status=201)
