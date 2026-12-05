from django.contrib import admin

from apps.core.models import AuditLog
from common.admin import ReadOnlyAdminMixin


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["created_at", "user", "action", "entity", "entity_id", "result"]
    search_fields = ["entity", "entity_id", "user__username"]
    list_filter = ["entity", "action", "result"]
    date_hierarchy = "created_at"
