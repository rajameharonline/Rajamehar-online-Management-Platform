from rest_framework import serializers

from apps.billing.models import Invoice, InvoiceLine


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
