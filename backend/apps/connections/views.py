from django.db import IntegrityError, transaction
from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.connections.models import Connection
from apps.connections.provisioning import enqueue_sync
from apps.connections.serializers import (
    ConnectionSerializer,
    MacSerializer,
    StatusChangeSerializer,
)
from apps.connections.services import change_status
from apps.core.services import audit
from apps.monitoring.selectors import with_online_status
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, NOC, SUPPORT, HasRole

ALLOWED_TRANSITIONS = {
    "activate": ({"pending", "suspended"}, Connection.Status.ACTIVE),
    "suspend": ({"active"}, Connection.Status.SUSPENDED),
    "disconnect": ({"active", "suspended", "pending"}, Connection.Status.DISCONNECTED),
}


class ConnectionViewSet(AuditedMixin, viewsets.ModelViewSet):
    serializer_class = ConnectionSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT, NOC]
    lookup_field = "public_id"
    http_method_names = ["get", "post", "patch", "head", "options"]  # no delete: disconnect instead
    entity = "connection"

    def get_queryset(self):
        qs = with_online_status(
            Connection.objects.select_related("customer").prefetch_related("macs").order_by("id")
        )
        p = self.request.query_params
        if p.get("online") in ("online", "offline", "unknown"):
            qs = qs.filter(online_status=p["online"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("customer"):
            qs = qs.filter(customer__public_id=p["customer"])
        if p.get("search"):
            term = p["search"].strip()
            qs = qs.filter(
                Q(pppoe_username__icontains=term)
                | Q(customer__name__icontains=term)
                | Q(customer__customer_code__icontains=term)
            )
        return qs

    def perform_update(self, serializer):
        changed = {k: str(v) for k, v in serializer.validated_data.items() if k != "pppoe_password"}
        conn = serializer.save()
        audit(self.request.user, "update", self.entity, conn.public_id, changed)
        if conn.status in (Connection.Status.ACTIVE, Connection.Status.SUSPENDED):
            enqueue_sync(conn)  # plan/password/NAS change must reach the devices

    @action(detail=True, methods=["post"])
    def resync(self, request, public_id=None):
        conn = self.get_object()
        enqueue_sync(conn)
        return Response({"detail": "queued"}, status=202)

    def _transition(self, request, name):
        conn = self.get_object()
        allowed_from, target = ALLOWED_TRANSITIONS[name]
        if conn.status not in allowed_from:
            return Response({"detail": f"Cannot {name} a {conn.status} connection"}, status=409)
        ser = StatusChangeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        change_status(conn, target, ser.validated_data["reason"], by=request.user)
        audit(
            request.user,
            name,
            self.entity,
            conn.public_id,
            {"reason": ser.validated_data["reason"]},
        )
        return Response(self.get_serializer(conn).data)

    @extend_schema(request=StatusChangeSerializer)
    @action(detail=True, methods=["post"])
    def activate(self, request, public_id=None):
        return self._transition(request, "activate")

    @extend_schema(request=StatusChangeSerializer)
    @action(detail=True, methods=["post"])
    def suspend(self, request, public_id=None):
        return self._transition(request, "suspend")

    @extend_schema(request=StatusChangeSerializer)
    @action(detail=True, methods=["post"])
    def disconnect(self, request, public_id=None):
        return self._transition(request, "disconnect")

    @extend_schema(request=MacSerializer, responses=MacSerializer)
    @action(detail=True, methods=["post"])
    def macs(self, request, public_id=None):
        conn = self.get_object()
        ser = MacSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                ser.save(connection=conn)
        except IntegrityError:
            return Response({"detail": "MAC already active on another connection"}, status=409)
        audit(request.user, "add_mac", self.entity, conn.public_id, {"mac": ser.data["mac"]})
        return Response(ser.data, status=201)
