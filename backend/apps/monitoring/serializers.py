from rest_framework import serializers

from apps.monitoring.models import RadiusSession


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
