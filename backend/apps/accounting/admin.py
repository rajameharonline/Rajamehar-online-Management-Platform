from django.contrib import admin

from apps.accounting.models import CashClosing, Expense, ExpenseCategory
from common.admin import ReadOnlyAdminMixin


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "is_active"]


@admin.register(Expense)
class ExpenseAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Read-only: created and voided only through the API (idempotent, audited)."""

    list_display = ["spent_on", "category", "amount", "paid_via", "created_by", "voided_at"]
    list_filter = ["category", "paid_via"]


@admin.register(CashClosing)
class CashClosingAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["business_date", "cashier", "expected_cash", "counted_cash", "difference"]
