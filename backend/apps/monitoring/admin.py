from django.contrib import admin

from apps.monitoring.models import RadiusSession
from common.admin import ReadOnlyAdminMixin


@admin.register(RadiusSession)
class RadiusSessionAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Written only by the radacct sync job."""

    list_display = ["acct_session_id", "connection", "mac", "mac_mismatch", "started_at"]
    list_filter = ["mac_mismatch"]
    search_fields = ["acct_session_id", "connection__pppoe_username", "mac"]
