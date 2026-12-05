from django.contrib import admin

from apps.monitoring.models import (
    Alert,
    ConnectionStatusLog,
    DeviceHealth,
    DeviceStatusLog,
    Incident,
    IncidentConnection,
    OnuSignalLog,
    RadiusSession,
)
from common.admin import ReadOnlyAdminMixin


@admin.register(RadiusSession)
class RadiusSessionAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Written only by the radacct sync job."""

    list_display = ["acct_session_id", "connection", "mac", "mac_mismatch", "started_at"]
    list_filter = ["mac_mismatch"]
    search_fields = ["acct_session_id", "connection__pppoe_username", "mac"]


@admin.register(DeviceHealth)
class DeviceHealthAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["device", "status", "consecutive_failures", "latency_ms", "last_checked_at"]
    list_filter = ["status"]


@admin.register(DeviceStatusLog)
class DeviceStatusLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["device", "is_up", "latency_ms", "checked_at"]


@admin.register(Alert)
class AlertAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["device", "kind", "severity", "opened_at", "resolved_at", "ack_by"]
    list_filter = ["kind", "severity"]


@admin.register(OnuSignalLog)
class OnuSignalLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["onu", "sampled_at", "rx_power_dbm", "tx_power_dbm", "status"]
    list_filter = ["status"]


class IncidentConnectionInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = IncidentConnection
    extra = 0


@admin.register(Incident)
class IncidentAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["device", "olt_port", "started_at", "ended_at", "affected_count"]
    inlines = [IncidentConnectionInline]


@admin.register(ConnectionStatusLog)
class ConnectionStatusLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["connection", "status", "changed_at"]
    list_filter = ["status"]
    search_fields = ["connection__pppoe_username"]
