from django.contrib import admin

from apps.payments.models import Allocation, GatewayTxn, Payment


class AllocationInline(admin.TabularInline):
    model = Allocation
    extra = 0
    readonly_fields = ["invoice", "amount"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["customer", "method", "amount", "status", "paid_at", "received_by"]
    search_fields = ["customer__name", "customer__customer_code", "idempotency_key"]
    list_filter = ["method", "status"]
    readonly_fields = ["public_id"]
    inlines = [AllocationInline]

    def has_add_permission(self, request):
        return False  # created only through record_payment / bKash flow (idempotency keys)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(GatewayTxn)
class GatewayTxnAdmin(admin.ModelAdmin):
    list_display = ["payment", "gateway", "status", "amount", "trx_id", "verified_at"]
    search_fields = ["merchant_invoice_no", "trx_id", "bkash_payment_id"]
    list_filter = ["status"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
