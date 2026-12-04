from rest_framework import serializers

from apps.customers.models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Customer
        fields = [
            "id",
            "customer_code",
            "name",
            "phone",
            "email",
            "address",
            "zone",
            "reseller",
            "status",
            "joined_at",
        ]
        read_only_fields = ["status"]
