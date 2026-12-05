from django.contrib import admin

from apps.customers.models import Customer, Reseller, Zone


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ["name", "type", "parent"]
    search_fields = ["name"]


@admin.register(Reseller)
class ResellerAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "commission_pct", "wallet_balance"]
    search_fields = ["name", "phone"]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["customer_code", "name", "phone", "status", "zone", "deleted_at"]
    search_fields = ["customer_code", "name", "phone"]
    list_filter = ["status", "zone"]
    exclude = ["nid_enc"]  # encrypted at the service layer; never shown, even as ciphertext
    readonly_fields = ["public_id"]
