from rest_framework import serializers

from apps.notifications.models import Message


class MessageSerializer(serializers.ModelSerializer):
    customer = serializers.UUIDField(source="customer.public_id", read_only=True, allow_null=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True, allow_null=True)
    customer_code = serializers.CharField(
        source="customer.customer_code", read_only=True, allow_null=True
    )

    class Meta:
        model = Message
        # body is left out of the list on purpose (it can hold customer details); subject is enough
        fields = [
            "id",
            "channel",
            "template_code",
            "to_addr",
            "subject",
            "status",
            "attempts",
            "error",
            "sent_at",
            "created_at",
            "customer",
            "customer_name",
            "customer_code",
        ]
