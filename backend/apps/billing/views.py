from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from apps.billing.models import Adjustment, Invoice
from apps.billing.serializers import (
    AdjustmentCreateSerializer,
    AdjustmentSerializer,
    InvoiceSerializer,
)
from apps.billing.services import approve_adjustment, create_adjustment
from apps.core.services import audit
from apps.notifications.customer import resend_invoice_notice
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


class NotifyResultSerializer(serializers.Serializer):
    queued = serializers.IntegerField()


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Invoices are created only by the billing job; the API is read-only."""

    serializer_class = InvoiceSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"

    @property
    def allowed_roles(self):
        return [ADMIN, BILLING] if self.action == "notify" else [ADMIN, BILLING, SUPPORT]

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

    @extend_schema(request=None, responses=NotifyResultSerializer)
    @action(detail=True, methods=["post"], url_path="notify")
    def notify(self, request, public_id=None):
        """Send the invoice notice to the customer again (staff resend, not de-duplicated)."""
        invoice = self.get_object()
        queued = resend_invoice_notice(invoice)
        if not queued:
            return Response(
                {"detail": "গ্রাহকের ইমেইল/ফোন নেই বা নোটিফিকেশন চ্যানেল চালু নেই"},
                status=status.HTTP_409_CONFLICT,
            )
        audit(request.user, "notify", "invoice", invoice.public_id, {"queued": queued})
        return Response({"queued": queued})


class AdjustmentViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Billing adjustments (PRD §10.4): create proposes, `approve` posts the ledger entry.
    No update/delete — financial corrections are append-forward, never edited."""

    serializer_class = AdjustmentSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"
    entity = "adjustment"

    @property
    def allowed_roles(self):
        if self.action == "approve":
            return [ADMIN]
        if self.action == "create":
            return [ADMIN, BILLING]
        return [ADMIN, BILLING, SUPPORT]

    def get_queryset(self):
        qs = Adjustment.objects.select_related(
            "customer", "invoice", "created_by", "approved_by"
        ).order_by("-created_at")
        p = self.request.query_params
        if p.get("customer"):
            qs = qs.filter(customer__public_id=p["customer"])
        if p.get("invoice"):
            qs = qs.filter(invoice__public_id=p["invoice"])
        return qs

    def create(self, request, *args, **kwargs):
        ser = AdjustmentCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invoice = get_object_or_404(Invoice, public_id=ser.validated_data["invoice"])
        adjustment = create_adjustment(
            invoice,
            ser.validated_data["kind"],
            ser.validated_data["amount"],
            ser.validated_data["reason"],
            created_by=request.user,
        )
        audit(
            request.user,
            "create",
            self.entity,
            adjustment.public_id,
            {
                "kind": adjustment.kind,
                "amount": str(adjustment.amount),
                "invoice": str(invoice.public_id),
            },
        )
        return Response(AdjustmentSerializer(adjustment).data, status=201)

    @action(detail=True, methods=["post"])
    def approve(self, request, public_id=None):
        adjustment = self.get_object()
        if adjustment.approved_by_id:
            return Response({"detail": "ইতিমধ্যে অনুমোদিত"}, status=409)
        if adjustment.created_by_id == request.user.pk and not request.user.is_superuser:
            return Response({"detail": "নিজের তৈরি সমন্বয় নিজে অনুমোদন করা যাবে না"}, status=403)
        adjustment = approve_adjustment(adjustment, approved_by=request.user)
        audit(
            request.user,
            "approve",
            self.entity,
            adjustment.public_id,
            {"amount": str(adjustment.amount)},
        )
        return Response(AdjustmentSerializer(adjustment).data)
