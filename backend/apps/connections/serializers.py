from rest_framework import serializers

from apps.connections.models import Connection, ConnectionMac
from apps.customers.models import Customer


class MacSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConnectionMac
        fields = ["mac", "is_active", "first_seen", "last_seen"]
        read_only_fields = ["first_seen", "last_seen"]

    def validate_mac(self, value):
        from common.mac import normalize_mac

        try:
            return normalize_mac(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class ConnectionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.SlugRelatedField(slug_field="public_id", queryset=Customer.objects.all())
    macs = MacSerializer(many=True, read_only=True)

    class Meta:
        model = Connection
        fields = [
            "id",
            "customer",
            "plan",
            "type",
            "pppoe_username",
            "static_ip",
            "status",
            "activated_at",
            "billing_day",
            "macs",
        ]
        read_only_fields = ["status", "activated_at"]  # status changes only via actions

    def validate_billing_day(self, value):
        if not 1 <= value <= 28:
            raise serializers.ValidationError("billing_day must be 1-28")
        return value


class StatusChangeSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=200)
