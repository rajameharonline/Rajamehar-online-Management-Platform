from rest_framework import viewsets

from apps.billing.models import Invoice
from apps.billing.serializers import InvoiceSerializer
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Invoices are created only by the billing job; the API is read-only."""

    serializer_class = InvoiceSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]
    lookup_field = "public_id"

    def get_queryset(self):
        qs = (
            Invoice.objects.select_related("customer", "connection")
            .prefetch_related("lines")
            .order_by("-period_month", "id")
        )
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("customer"):
            qs = qs.filter(customer__public_id=p["customer"])
        return qs
