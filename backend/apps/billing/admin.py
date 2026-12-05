from django.contrib import admin

from apps.billing.models import Adjustment, Invoice, InvoiceLine, LedgerEntry
from common.admin import ReadOnlyAdminMixin


class InvoiceLineInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["invoice_no", "customer", "period_month", "total", "paid_amount", "status"]
    search_fields = ["invoice_no", "customer__name", "customer__customer_code"]
    list_filter = ["status"]
    readonly_fields = ["public_id"]
    inlines = [InvoiceLineInline]

    def has_delete_permission(self, request, obj=None):
        return False  # financial rows: corrections are adjustment entries, not deletes


@admin.register(LedgerEntry)
class LedgerEntryAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["customer", "entry_type", "debit", "credit", "balance_after", "posted_at"]
    search_fields = ["customer__name", "customer__customer_code"]
    list_filter = ["entry_type"]


@admin.register(Adjustment)
class AdjustmentAdmin(admin.ModelAdmin):
    list_display = [
        "customer",
        "invoice",
        "kind",
        "amount",
        "created_by",
        "approved_by",
        "approved_at",
    ]
    search_fields = ["customer__name", "customer__customer_code", "invoice__invoice_no"]
    list_filter = ["kind"]
    readonly_fields = ["public_id", "approved_by", "approved_at"]

    def has_add_permission(self, request):
        return False  # created only through the API's create_adjustment (ties created_by)

    def has_delete_permission(self, request, obj=None):
        return False
