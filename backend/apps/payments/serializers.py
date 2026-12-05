from django.utils import timezone
from rest_framework import serializers

from apps.payments.models import Allocation, PayLink, Payment


class PaymentCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=1)
    method = serializers.ChoiceField(choices=[Payment.Method.CASH, Payment.Method.BANK])


class PaymentSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.UUIDField(source="customer.public_id", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "customer", "method", "amount", "status", "paid_at"]


class AllocationSerializer(serializers.ModelSerializer):
    invoice = serializers.UUIDField(source="invoice.public_id", read_only=True)
    invoice_no = serializers.CharField(source="invoice.invoice_no", read_only=True)

    class Meta:
        model = Allocation
        fields = ["invoice", "invoice_no", "amount"]


class PaymentDetailSerializer(PaymentSerializer):
    received_by = serializers.CharField(source="received_by.username", read_only=True)
    allocations = AllocationSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_code = serializers.CharField(source="customer.customer_code", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    trx_id = serializers.SerializerMethodField()

    class Meta(PaymentSerializer.Meta):
        fields = PaymentSerializer.Meta.fields + [
            "note",
            "received_by",
            "allocations",
            "customer_name",
            "customer_code",
            "customer_phone",
            "trx_id",
        ]

    def get_trx_id(self, obj) -> str | None:
        txn = getattr(obj, "gateway_txn", None)  # reverse one-to-one: missing -> None
        return (txn.trx_id or None) if txn else None


class BkashCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=1, max_value=100000
    )


class BkashCreateResponseSerializer(serializers.Serializer):
    payment = serializers.UUIDField()
    bkash_url = serializers.URLField()


class PayLinkCreateSerializer(serializers.Serializer):
    invoice = serializers.UUIDField()


class PayLinkSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    invoice = serializers.UUIDField(source="invoice.public_id", read_only=True)
    created_by = serializers.CharField(source="created_by.username", read_only=True)
    state = serializers.SerializerMethodField()

    class Meta:
        model = PayLink
        fields = [
            "id",
            "invoice",
            "created_by",
            "created_at",
            "expires_at",
            "revoked_at",
            "last_used_at",
            "state",
        ]
        read_only_fields = fields

    def get_state(self, obj) -> str:
        if obj.revoked_at:
            return "revoked"
        return "expired" if obj.expires_at <= timezone.now() else "active"


class PayLinkCreatedSerializer(PayLinkSerializer):
    url = serializers.CharField(read_only=True)

    class Meta(PayLinkSerializer.Meta):
        fields = PayLinkSerializer.Meta.fields + ["url"]
        read_only_fields = fields


class PublicInvoiceSerializer(serializers.Serializer):
    """What an unauthenticated link holder sees: no phone, address or other invoices."""

    invoice_no = serializers.CharField()
    customer_name = serializers.CharField()
    customer_code = serializers.CharField()
    period_month = serializers.DateField()
    total = serializers.DecimalField(max_digits=12, decimal_places=2)
    amount_due = serializers.DecimalField(max_digits=12, decimal_places=2)
    status = serializers.CharField()
    expires_at = serializers.DateTimeField()


class PublicCheckoutSerializer(serializers.Serializer):
    bkash_url = serializers.URLField()
