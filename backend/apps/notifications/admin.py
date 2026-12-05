from django.contrib import admin

from apps.notifications.models import Message
from common.admin import ReadOnlyAdminMixin


@admin.register(Message)
class MessageAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Delivery log; failed rows after the last retry are the dead-letter queue."""

    list_display = ["created_at", "channel", "template_code", "to_addr", "status", "attempts"]
    list_filter = ["channel", "status", "template_code"]
    search_fields = ["to_addr"]
    readonly_fields = [f.name for f in Message._meta.fields]
