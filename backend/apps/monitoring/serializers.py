from rest_framework import serializers

from apps.monitoring.models import (
    Alert,
    ConnectionStatusLog,
    Incident,
    IncidentConnection,
    RadiusSession,
)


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


class IncidentConnectionSerializer(serializers.ModelSerializer):
    connection = serializers.UUIDField(source="connection.public_id")
    pppoe_username = serializers.CharField(source="connection.pppoe_username", allow_null=True)
    customer_name = serializers.CharField(source="connection.customer.name")

    class Meta:
        model = IncidentConnection
        fields = ["connection", "pppoe_username", "customer_name"]
        read_only_fields = fields


class IncidentSerializer(serializers.ModelSerializer):
    device = serializers.UUIDField(source="device.public_id", read_only=True)
    device_name = serializers.CharField(source="device.name", read_only=True)
    port_no = serializers.IntegerField(source="olt_port.port_no", read_only=True)
    ticket = serializers.SerializerMethodField()
    ticket_no = serializers.SerializerMethodField()
    connections = IncidentConnectionSerializer(many=True, read_only=True)

    class Meta:
        model = Incident
        fields = [
            "id",
            "device",
            "device_name",
            "port_no",
            "started_at",
            "ended_at",
            "affected_count",
            "baseline_online",
            "ticket",
            "ticket_no",
            "connections",
        ]
        read_only_fields = fields

    def _ticket(self, obj):
        tickets = list(obj.tickets.all())  # prefetched
        return tickets[0] if tickets else None

    def get_ticket(self, obj) -> str | None:
        t = self._ticket(obj)
        return str(t.public_id) if t else None

    def get_ticket_no(self, obj) -> str | None:
        t = self._ticket(obj)
        return t.ticket_no if t else None


class DowntimeQuerySerializer(serializers.Serializer):
    """`?start=YYYY-MM-DD&end=YYYY-MM-DD` (end inclusive); default: this month so far."""

    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, attrs):
        from datetime import timedelta

        from django.utils import timezone

        from apps.monitoring.reports import MAX_DAYS

        today = timezone.localdate()
        start = attrs.get("start") or today.replace(day=1)
        end = attrs.get("end") or today
        if end < start:
            raise serializers.ValidationError("end must not be before start")
        if end - start > timedelta(days=MAX_DAYS):
            raise serializers.ValidationError(f"period longer than {MAX_DAYS} days")
        return {"start": start, "end": end}


class _PortDowntimeSerializer(serializers.Serializer):
    device = serializers.UUIDField()
    device_name = serializers.CharField()
    port_no = serializers.IntegerField()
    incidents = serializers.IntegerField()
    affected_onus = serializers.IntegerField()
    downtime_minutes = serializers.FloatField()
    availability_pct = serializers.FloatField()


class _ConnectionDowntimeSerializer(serializers.Serializer):
    connection = serializers.UUIDField()
    pppoe_username = serializers.CharField(allow_null=True)
    customer_name = serializers.CharField()
    incidents = serializers.IntegerField()
    downtime_minutes = serializers.FloatField()
    availability_pct = serializers.FloatField()


class _ConnectionOfflineSerializer(serializers.Serializer):
    connection = serializers.UUIDField()
    pppoe_username = serializers.CharField(allow_null=True)
    customer_name = serializers.CharField()
    drops = serializers.IntegerField()
    downtime_minutes = serializers.FloatField()
    availability_pct = serializers.FloatField()


class _DowntimeSummarySerializer(serializers.Serializer):
    incidents = serializers.IntegerField()
    ongoing = serializers.IntegerField()
    outage_minutes = serializers.FloatField()
    affected_connections = serializers.IntegerField()
    connection_downtime_minutes = serializers.FloatField()
    offline_connections = serializers.IntegerField()
    offline_minutes = serializers.FloatField()


class _TicketSlaSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    met = serializers.IntegerField()
    breached = serializers.IntegerField()
    pending = serializers.IntegerField()
    no_sla = serializers.IntegerField()
    met_pct = serializers.FloatField(allow_null=True)


class DowntimeReportSerializer(serializers.Serializer):
    start = serializers.DateField(source="from")
    end = serializers.DateField(source="to")
    period_minutes = serializers.FloatField()
    summary = _DowntimeSummarySerializer()
    ports = _PortDowntimeSerializer(many=True)
    connections = _ConnectionDowntimeSerializer(many=True)
    offline = _ConnectionOfflineSerializer(many=True)
    tickets = _TicketSlaSerializer()


class ConnectionStatusLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConnectionStatusLog
        fields = ["id", "status", "changed_at"]


class _UsageDay(serializers.Serializer):
    day = serializers.DateField()
    bytes_in = serializers.IntegerField()
    bytes_out = serializers.IntegerField()


class _UsageMonth(serializers.Serializer):
    month = serializers.DateField()
    bytes_in = serializers.IntegerField()
    bytes_out = serializers.IntegerField()


class ConnectionUsageSerializer(serializers.Serializer):
    month = serializers.DateField()
    bytes_in = serializers.IntegerField()
    bytes_out = serializers.IntegerField()
    daily = _UsageDay(many=True)
    monthly = _UsageMonth(many=True)


class TopUserSerializer(serializers.Serializer):
    connection = serializers.UUIDField()
    pppoe_username = serializers.CharField(allow_null=True)
    customer_name = serializers.CharField()
    plan_name = serializers.CharField()
    bytes_in = serializers.IntegerField()
    bytes_out = serializers.IntegerField()
    total = serializers.IntegerField()
