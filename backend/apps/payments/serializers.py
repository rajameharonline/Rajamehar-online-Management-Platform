from rest_framework import serializers

from apps.payments.models import Payment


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


class BkashCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=1, max_value=100000
    )


class BkashCreateResponseSerializer(serializers.Serializer):
    payment = serializers.UUIDField()
    bkash_url = serializers.URLField()
