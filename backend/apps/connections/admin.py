from django.contrib import admin

from apps.connections.models import Connection, ConnectionMac, PlanChange, StatusHistory
from common.admin import ReadOnlyAdminMixin


class ConnectionMacInline(admin.TabularInline):
    model = ConnectionMac
    extra = 0


class StatusHistoryInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = StatusHistory
    extra = 0


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = ["pppoe_username", "customer", "plan", "status", "sync_status", "nas"]
    search_fields = ["pppoe_username", "customer__name", "customer__customer_code"]
    list_filter = ["status", "sync_status", "type"]
    exclude = ["password_ref"]  # Fernet-encrypted; change via the API's set_pppoe_password flow
    readonly_fields = ["public_id", "activated_at", "sync_status", "sync_error", "synced_at"]
    inlines = [ConnectionMacInline, StatusHistoryInline]


@admin.register(StatusHistory)
class StatusHistoryAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["connection", "from_status", "to_status", "reason", "changed_by", "changed_at"]
    list_filter = ["to_status"]


@admin.register(PlanChange)
class PlanChangeAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["connection", "from_plan", "to_plan", "prorata_amount", "changed_at"]
    list_select_related = ["connection", "from_plan", "to_plan"]
