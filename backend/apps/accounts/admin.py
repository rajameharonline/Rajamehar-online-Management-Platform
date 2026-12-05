from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import Role, User


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(User)
class RajamehaUserAdmin(UserAdmin):
    list_display = ["username", "email", "is_active", "is_superuser"]
    filter_horizontal = (*UserAdmin.filter_horizontal, "roles")
