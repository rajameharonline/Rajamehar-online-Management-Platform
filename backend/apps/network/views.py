import ipaddress

from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.services import audit
from apps.network.models import CredentialRef, Device
from apps.network.serializers import CredentialRefSerializer, DeviceSerializer
from common.permissions import ADMIN, NOC, SUPPORT, HasRole
from common.secrets_store import MissingCredential, get_credential

READ_ONLY = ("GET", "HEAD", "OPTIONS")


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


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


class DeviceViewSet(AuditedMixin, viewsets.ModelViewSet):
    serializer_class = DeviceSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"
    entity = "device"

    @property
    def allowed_roles(self):
        # support may look; only admin/noc change devices
        return [ADMIN, NOC, SUPPORT] if self.request.method in READ_ONLY else [ADMIN, NOC]

    def get_queryset(self):
        qs = Device.objects.filter(deleted_at__isnull=True).order_by("id")
        p = self.request.query_params
        for field in ("type", "zone"):
            if p.get(field):
                qs = qs.filter(**{field: p[field]})
        if p.get("is_active") in ("true", "false"):
            qs = qs.filter(is_active=p["is_active"] == "true")
        if p.get("search"):
            term = p["search"]
            # mgmt_ip is inet on Postgres: only compare when the term is a valid IP
            qs = qs.filter(Q(name__icontains=term) | (Q(mgmt_ip=term) if _is_ip(term) else Q()))
        return qs

    def perform_destroy(self, instance):
        if instance.connection_set.exists():
            raise ValidationError("Device still has connections; move them first")
        instance.deleted_at = timezone.now()
        instance.is_active = False
        instance.save(update_fields=["deleted_at", "is_active", "updated_at"])
        audit(self.request.user, "delete", self.entity, instance.public_id)

    @action(detail=True, methods=["get"])
    def credential_check(self, request, public_id=None):
        """Confirms the vault has the referenced secrets, without revealing them."""
        device = self.get_object()
        result = {}
        for field in ("credential", "radius_credential"):
            ref = getattr(device, field)
            if ref is None:
                result[field] = "not_set"
                continue
            try:
                get_credential(ref.vault_key)
                result[field] = "ok"
            except MissingCredential:
                result[field] = "missing_in_vault"
        return Response(result)


class CredentialRefViewSet(AuditedMixin, viewsets.ModelViewSet):
    queryset = CredentialRef.objects.order_by("id")
    serializer_class = CredentialRefSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN]
    http_method_names = ["get", "post", "patch", "head", "options"]
    entity = "credential_ref"
