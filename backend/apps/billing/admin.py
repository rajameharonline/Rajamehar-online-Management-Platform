from django.contrib import admin

from apps.billing.models import Invoice, InvoiceLine, LedgerEntry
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
