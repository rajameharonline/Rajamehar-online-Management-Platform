from django.contrib import admin

from apps.network.models import CredentialRef, Device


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
    readonly_fields = ["public_id", "last_seen"]
