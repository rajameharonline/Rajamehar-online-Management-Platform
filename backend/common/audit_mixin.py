"""Reusable create/update/delete auditing for DRF ModelViewSets.

Set `entity` to the audit entity name; the view's existing perform_create/update/destroy
behaviour (soft delete, etc.) should call super() to still get audited, or audit() directly
if it fully overrides the base method.
"""

from apps.core.services import audit


class AuditedMixin:
    entity = ""

    def _id(self, obj):
        return getattr(obj, "public_id", obj.pk)

    def perform_create(self, serializer):
        obj = serializer.save()
        audit(self.request.user, "create", self.entity, self._id(obj), serializer.data)

    def perform_update(self, serializer):
        obj = serializer.save()
        changed = {k: str(v) for k, v in serializer.validated_data.items()}
        audit(self.request.user, "update", self.entity, self._id(obj), changed)

    def perform_destroy(self, instance):
        self.audit_delete(instance)

    def audit_delete(self, instance, detail=None):
        """Call this directly when perform_destroy is overridden (e.g. for a soft delete)."""
        audit(self.request.user, "delete", self.entity, self._id(instance), detail)
