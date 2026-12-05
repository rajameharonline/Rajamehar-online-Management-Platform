from django.contrib import admin

from apps.plans.models import Plan, PlanPrice


class PlanPriceInline(admin.TabularInline):
    model = PlanPrice
    extra = 0
    readonly_fields = ["price", "vat_pct", "effective_from", "effective_to"]

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ["name", "download_kbps", "upload_kbps", "billing_type", "is_active"]
    search_fields = ["name"]
    list_filter = ["billing_type", "is_active"]
    inlines = [PlanPriceInline]
