from rest_framework import serializers

from apps.payments.models import Allocation, Payment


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

    class Meta(PaymentSerializer.Meta):
        fields = PaymentSerializer.Meta.fields + ["note", "received_by", "allocations"]


class BkashCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=1, max_value=100000
    )


class BkashCreateResponseSerializer(serializers.Serializer):
    payment = serializers.UUIDField()
    bkash_url = serializers.URLField()
