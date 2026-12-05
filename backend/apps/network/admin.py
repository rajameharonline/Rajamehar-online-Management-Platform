from django.contrib import admin

from apps.network.models import CredentialRef, Device, OltPort, Onu


@admin.register(CredentialRef)
class CredentialRefAdmin(admin.ModelAdmin):
    list_display = ["vault_key", "kind", "updated_at"]
    search_fields = ["vault_key"]
    list_filter = ["kind"]


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ["name", "type", "mgmt_ip", "zone", "is_active", "last_seen"]
    search_fields = ["name", "mgmt_ip"]
    list_filter = ["type", "is_active"]
    readonly_fields = ["public_id", "last_seen", "polling_method"]


@admin.register(OltPort)
class OltPortAdmin(admin.ModelAdmin):
    list_display = ["device", "port_no", "port_type", "max_onu"]
    list_filter = ["port_type"]


@admin.register(Onu)
class OnuAdmin(admin.ModelAdmin):
    """Poller-owned fields are read-only; staff may only bind the ONU to a connection."""

    list_display = ["serial", "olt_port", "onu_index", "status", "rx_power_dbm", "connection"]
    search_fields = ["serial", "mac"]
    list_filter = ["status"]
    raw_id_fields = ["connection"]
    readonly_fields = [
        "public_id",
        "olt_port",
        "onu_index",
        "serial",
        "mac",
        "model",
        "status",
        "rx_power_dbm",
        "tx_power_dbm",
        "registered_at",
        "last_polled_at",
        "last_logged_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
