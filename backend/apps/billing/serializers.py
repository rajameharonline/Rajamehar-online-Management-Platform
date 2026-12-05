from decimal import Decimal

from rest_framework import serializers

from apps.billing.models import Adjustment, Invoice, InvoiceLine


class InvoiceLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLine
        fields = ["description", "qty", "unit_price", "amount"]


class InvoiceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.UUIDField(source="customer.public_id", read_only=True)
    connection = serializers.UUIDField(source="connection.public_id", read_only=True)
    lines = InvoiceLineSerializer(many=True, read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_no",
            "customer",
            "connection",
            "period_month",
            "subtotal",
            "vat",
            "discount",
            "total",
            "paid_amount",
            "due_date",
            "status",
            "lines",
        ]


class AdjustmentSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.UUIDField(source="customer.public_id", read_only=True)
    invoice = serializers.UUIDField(source="invoice.public_id", read_only=True)
    invoice_no = serializers.CharField(source="invoice.invoice_no", read_only=True)
    created_by = serializers.CharField(source="created_by.username", read_only=True)
    approved_by = serializers.CharField(
        source="approved_by.username", read_only=True, allow_null=True
    )

    class Meta:
        model = Adjustment
        fields = [
            "id",
            "customer",
            "invoice",
            "invoice_no",
            "kind",
            "amount",
            "reason",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
        ]


class AdjustmentCreateSerializer(serializers.Serializer):
    invoice = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=Adjustment.Kind.choices)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    reason = serializers.CharField()
