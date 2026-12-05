from rest_framework import serializers

from apps.monitoring.models import Alert, RadiusSession


class RadiusSessionSerializer(serializers.ModelSerializer):
    connection = serializers.UUIDField(source="connection.public_id", read_only=True)
    pppoe_username = serializers.CharField(source="connection.pppoe_username", read_only=True)

    class Meta:
        model = RadiusSession
        fields = [
            "id",
            "connection",
            "pppoe_username",
            "acct_session_id",
            "nas_ip",
            "framed_ip",
            "mac",
            "started_at",
            "stopped_at",
            "bytes_in",
            "bytes_out",
            "terminate_cause",
            "mac_mismatch",
        ]
        read_only_fields = fields


class AlertSerializer(serializers.ModelSerializer):
    device = serializers.UUIDField(source="device.public_id", read_only=True)
    device_name = serializers.CharField(source="device.name", read_only=True)
    device_ip = serializers.CharField(source="device.mgmt_ip", read_only=True)
    ack_by = serializers.CharField(source="ack_by.username", read_only=True, default=None)
    onu = serializers.UUIDField(source="onu.public_id", read_only=True, default=None)
    onu_serial = serializers.CharField(source="onu.serial", read_only=True, default=None)

    class Meta:
        model = Alert
        fields = [
            "id",
            "device",
            "device_name",
            "device_ip",
            "onu",
            "onu_serial",
            "kind",
            "severity",
            "message",
            "opened_at",
            "resolved_at",
            "ack_by",
            "ack_at",
        ]
        read_only_fields = fields
