import ipaddress
from decimal import Decimal

from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.services import audit
from apps.monitoring.models import OnuSignalLog
from apps.network.models import CredentialRef, Device, OltPort, Onu
from apps.network.serializers import (
    CredentialRefSerializer,
    DeviceSerializer,
    OltPortSerializer,
    OnuSerializer,
    OnuSignalLogSerializer,
)
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, NOC, SUPPORT, HasRole
from common.secrets_store import MissingCredential, get_credential

READ_ONLY = ("GET", "HEAD", "OPTIONS")


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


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
        qs = Device.objects.filter(deleted_at__isnull=True).select_related("health").order_by("id")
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

    @extend_schema(request=None, responses={202: None})
    @action(detail=True, methods=["post"])
    def poll(self, request, public_id=None):
        """Queue an immediate OLT poll (the beat job polls every OLT_POLL_INTERVAL_SECONDS)."""
        device = self.get_object()
        if device.type != Device.Type.OLT:
            return Response({"detail": "Not an OLT"}, status=status.HTTP_409_CONFLICT)
        from apps.monitoring.tasks import poll_olt_task

        poll_olt_task.delay(device.pk)
        audit(request.user, "poll", self.entity, device.public_id)
        return Response(status=status.HTTP_202_ACCEPTED)


class OltPortViewSet(viewsets.ReadOnlyModelViewSet):
    """PON ports of one OLT (`?device=<public_id>`) with online/total ONU counts (PRD §5.2 P1)."""

    serializer_class = OltPortSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]
    pagination_class = None

    def get_queryset(self):
        device = self.request.query_params.get("device")
        if not device:
            return OltPort.objects.none()
        return OltPort.objects.filter(device__public_id=device).annotate(
            total=Count("onus"), online=Count("onus", filter=Q(onus__status=Onu.Status.ONLINE))
        )


class OnuViewSet(AuditedMixin, viewsets.ModelViewSet):
    serializer_class = OnuSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]
    lookup_field = "public_id"
    http_method_names = ["get", "patch", "head", "options"]
    entity = "onu"

    def get_queryset(self):
        qs = Onu.objects.select_related("olt_port__device", "connection").order_by(
            "olt_port__device_id", "olt_port__port_no", "onu_index", "id"
        )
        p = self.request.query_params
        if p.get("device"):
            qs = qs.filter(olt_port__device__public_id=p["device"])
        if p.get("port"):
            qs = qs.filter(olt_port__port_no=p["port"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("connection"):
            qs = qs.filter(connection__public_id=p["connection"])
        if p.get("signal") == "low":
            qs = qs.filter(
                status=Onu.Status.ONLINE, rx_power_dbm__lt=Decimal(str(settings.ONU_LOW_RX_DBM))
            )
        if p.get("search"):
            term = p["search"].strip()
            qs = qs.filter(
                Q(serial__icontains=term)
                | Q(mac__icontains=term.lower())
                | Q(connection__pppoe_username__icontains=term)
            )
        return qs

    @extend_schema(responses=OnuSignalLogSerializer(many=True))
    @action(detail=True, methods=["get"])
    def signal(self, request, public_id=None):
        """Last 200 signal samples, newest first."""
        onu = self.get_object()
        logs = OnuSignalLog.objects.filter(onu=onu).order_by("-sampled_at")[:200]
        return Response(OnuSignalLogSerializer(logs, many=True).data)


class CredentialRefViewSet(AuditedMixin, viewsets.ModelViewSet):
    queryset = CredentialRef.objects.order_by("id")
    serializer_class = CredentialRefSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN]
    http_method_names = ["get", "post", "patch", "head", "options"]
    entity = "credential_ref"
