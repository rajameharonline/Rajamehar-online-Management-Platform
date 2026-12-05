from datetime import datetime
from decimal import Decimal

from django.conf import settings
from rest_framework import serializers

from apps.connections.models import Connection
from apps.monitoring.models import OnuSignalLog
from apps.network.models import CredentialRef, Device, OltPort, Onu


class CredentialRefSerializer(serializers.ModelSerializer):
    """Only the vault key is stored; the secret itself stays in the vault."""

    class Meta:
        model = CredentialRef
        fields = ["id", "vault_key", "kind", "updated_at"]

    def validate_vault_key(self, value):
        if not value.replace("_", "").isalnum():
            raise serializers.ValidationError("Use letters, digits and underscore only")
        return value.lower()


class DeviceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    health_status = serializers.SerializerMethodField()
    health_latency_ms = serializers.SerializerMethodField()
    health_checked_at = serializers.SerializerMethodField()

    class Meta:
        model = Device
        fields = [
            "id",
            "type",
            "vendor",
            "model",
            "name",
            "mgmt_ip",
            "api_port",
            "firmware",
            "zone",
            "credential",
            "radius_credential",
            "is_active",
            "last_seen",
            "polling_method",
            "health_status",
            "health_latency_ms",
            "health_checked_at",
        ]
        read_only_fields = ["last_seen", "polling_method"]

    def _health(self, obj):
        return getattr(obj, "health", None)  # monitoring.DeviceHealth, absent until first check

    def get_health_status(self, obj) -> str:
        h = self._health(obj)
        return h.status if h else "unknown"

    def get_health_latency_ms(self, obj) -> int | None:
        h = self._health(obj)
        return h.latency_ms if h else None

    def get_health_checked_at(self, obj) -> datetime | None:
        h = self._health(obj)
        return h.last_checked_at if h else None

    def validate(self, attrs):
        cred = attrs.get("credential", getattr(self.instance, "credential", None))
        if cred and cred.kind == CredentialRef.Kind.RADIUS:
            raise serializers.ValidationError({"credential": "Must be an api/ssh/snmp credential"})
        rad = attrs.get("radius_credential", getattr(self.instance, "radius_credential", None))
        if rad and rad.kind != CredentialRef.Kind.RADIUS:
            raise serializers.ValidationError({"radius_credential": "Must be a radius credential"})
        return attrs


class OltPortSerializer(serializers.ModelSerializer):
    online = serializers.IntegerField(read_only=True)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = OltPort
        fields = ["id", "port_no", "port_type", "max_onu", "online", "total"]


class OnuSerializer(serializers.ModelSerializer):
    """Everything comes from the OLT poller except `connection`, which staff set to bind an ONU
    to a subscriber (by connection public_id; null unbinds)."""

    id = serializers.UUIDField(source="public_id", read_only=True)
    connection = serializers.SlugRelatedField(
        slug_field="public_id",
        queryset=Connection.objects.all(),
        allow_null=True,
        required=False,
    )
    connection_username = serializers.CharField(
        source="connection.pppoe_username", read_only=True, default=None
    )
    device = serializers.UUIDField(source="olt_port.device.public_id", read_only=True, default=None)
    device_name = serializers.CharField(source="olt_port.device.name", read_only=True, default=None)
    port_no = serializers.IntegerField(source="olt_port.port_no", read_only=True, default=None)
    signal = serializers.SerializerMethodField()

    class Meta:
        model = Onu
        fields = [
            "id",
            "serial",
            "mac",
            "model",
            "status",
            "signal",
            "rx_power_dbm",
            "tx_power_dbm",
            "device",
            "device_name",
            "port_no",
            "onu_index",
            "connection",
            "connection_username",
            "registered_at",
            "last_polled_at",
        ]
        read_only_fields = [f for f in fields if f != "connection"]

    def get_signal(self, obj) -> str:
        if obj.rx_power_dbm is None:
            return "unknown"
        low = obj.rx_power_dbm < Decimal(str(settings.ONU_LOW_RX_DBM))
        return "low" if low else "ok"


class OnuSignalLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnuSignalLog
        fields = ["sampled_at", "rx_power_dbm", "tx_power_dbm", "status"]
