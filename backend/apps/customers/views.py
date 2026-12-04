from django.utils import timezone
from rest_framework import viewsets

from apps.customers.selectors import customers_queryset
from apps.customers.serializers import CustomerSerializer
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


class CustomerViewSet(AuditedMixin, viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]
    lookup_field = "public_id"
    entity = "customer"

    def get_queryset(self):
        p = self.request.query_params
        return customers_queryset(p.get("search", ""), p.get("status", ""))

    def perform_destroy(self, instance):  # soft delete only
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
        self.audit_delete(instance)
