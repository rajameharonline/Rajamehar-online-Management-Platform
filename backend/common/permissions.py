"""Role-based access: a view declares `allowed_roles`; superusers always pass."""

from rest_framework.permissions import BasePermission

ADMIN, BILLING, SUPPORT, NOC = "admin", "billing", "support", "noc"
TECHNICIAN = "technician"  # field staff: sees and works only their own work orders


class HasRole(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        allowed = getattr(view, "allowed_roles", None)
        if not allowed:
            return False  # deny by default
        return user.roles.filter(name__in=allowed).exists()
