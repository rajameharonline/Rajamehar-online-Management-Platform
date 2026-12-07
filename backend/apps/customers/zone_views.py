from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.response import Response

from apps.core.services import audit
from apps.customers.models import Zone
from apps.customers.serializers import ZoneSerializer
from apps.customers.zones import ZoneError, delete_zone, zone_stats
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, NOC, SUPPORT, TECHNICIAN, HasRole


class ZoneViewSet(AuditedMixin, viewsets.ModelViewSet):
    """Branches / POPs / areas. Everyone in the office reads (pickers, filters); admin writes."""

    serializer_class = ZoneSerializer
    permission_classes = [HasRole]
    pagination_class = None  # a small tree; the UI needs all of it at once
    entity = "zone"
    queryset = Zone.objects.order_by("name")

    @property
    def allowed_roles(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ADMIN, BILLING, SUPPORT, NOC, TECHNICIAN]
        return [ADMIN]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        # stats only for office roles; a technician-only user just needs names
        user = self.request.user
        if self.action in ("list", "retrieve") and (
            user.is_superuser or user.roles.exclude(name=TECHNICIAN).exists()
        ):
            ctx["stats"] = zone_stats()
        return ctx

    def destroy(self, request, *args, **kwargs):
        zone = self.get_object()
        zone_id, name = zone.pk, zone.name
        try:
            with transaction.atomic():
                delete_zone(zone)
        except ZoneError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        audit(request.user, "delete", self.entity, zone_id, {"name": name})
        return Response(status=status.HTTP_204_NO_CONTENT)
