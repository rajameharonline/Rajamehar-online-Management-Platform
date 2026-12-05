"""Shared admin helpers."""


class ReadOnlyAdminMixin:
    """For AppendOnlyModel-backed admins: viewable for debugging, never editable/deletable
    (the model itself also raises on save/delete after creation — see common.models)."""

    def has_add_permission(self, request, obj=None):  # inlines pass obj, ModelAdmin doesn't
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
