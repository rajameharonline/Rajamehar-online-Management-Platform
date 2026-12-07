from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.billing.prorata import PlanChangeError, quote
from apps.billing.prorata import change_plan as do_change_plan
from apps.connections.models import Connection
from apps.connections.provisioning import enqueue_sync
from apps.connections.serializers import (
    ConnectionSerializer,
    MacSerializer,
    PlanChangeRequestSerializer,
    PlanChangeSerializer,
    PlanQuoteSerializer,
    StatusChangeSerializer,
)
from apps.connections.services import TerminateError, change_status, terminate
from apps.core.services import audit
from apps.monitoring.selectors import with_online_status
from apps.plans.models import Plan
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
    lookup_field = "public_id"
    http_method_names = ["get", "post", "patch", "head", "options"]  # no delete: disconnect instead
    entity = "connection"

    @property
    def allowed_roles(self):
        if self.action == "terminate":
            return [ADMIN]  # irreversible
        if self.action in ("change_plan", "plan_quote"):
            return [ADMIN, BILLING]  # money
        return [ADMIN, BILLING, SUPPORT, NOC]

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

    @extend_schema(request=StatusChangeSerializer)
    @action(detail=True, methods=["post"])
    def terminate(self, request, public_id=None):
        conn = self.get_object()
        ser = StatusChangeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        reason = ser.validated_data["reason"]
        try:
            conn = terminate(conn, reason, by=request.user)
        except TerminateError as exc:
            return Response({"detail": str(exc)}, status=409)
        audit(request.user, "terminate", self.entity, conn.public_id, {"reason": reason})
        return Response(self.get_serializer(conn).data)

    def _plan_or_404(self, plan_id):
        return get_object_or_404(Plan, pk=plan_id, deleted_at__isnull=True)

    @extend_schema(
        parameters=[OpenApiParameter("plan", int, required=True)], responses=PlanQuoteSerializer
    )
    @action(detail=True, methods=["get"], url_path="plan-quote")
    def plan_quote(self, request, public_id=None):
        conn = self.get_object()
        try:
            plan = self._plan_or_404(int(request.query_params.get("plan", "")))
            q = quote(conn, plan)
        except ValueError:
            return Response({"detail": "plan is required"}, status=400)
        except PlanChangeError as exc:
            return Response({"detail": str(exc)}, status=409)
        data = {
            "plan": plan.pk,
            "plan_name": plan.name,
            "billed_this_month": q["regular_invoice"] is not None,
            **{k: q[k] for k in ("days_remaining", "days_in_month", "net", "vat", "total")},
        }
        return Response(PlanQuoteSerializer(data).data)

    @extend_schema(request=PlanChangeRequestSerializer, responses=PlanChangeSerializer)
    @action(detail=True, methods=["post"], url_path="change-plan")
    def change_plan(self, request, public_id=None):
        conn = self.get_object()
        ser = PlanChangeRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        plan = self._plan_or_404(ser.validated_data["plan"])
        try:
            change = do_change_plan(conn, plan, ser.validated_data["reason"], by=request.user)
        except PlanChangeError as exc:
            return Response({"detail": str(exc)}, status=409)
        audit(
            request.user,
            "change_plan",
            self.entity,
            conn.public_id,
            {
                "from": change.from_plan.name,
                "to": plan.name,
                "prorata": change.prorata_amount,
                "reason": change.reason,
            },
        )
        return Response(PlanChangeSerializer(change).data, status=201)

    @extend_schema(responses=PlanChangeSerializer(many=True))
    @action(detail=True, methods=["get"], url_path="plan-changes")
    def plan_changes(self, request, public_id=None):
        conn = self.get_object()
        qs = conn.plan_changes.select_related(
            "from_plan", "to_plan", "invoice", "adjustment", "changed_by"
        ).order_by("-changed_at")[:50]
        return Response(PlanChangeSerializer(qs, many=True).data)

    @extend_schema(request=MacSerializer, responses=MacSerializer)
    @action(detail=True, methods=["post"])
    def macs(self, request, public_id=None):
        conn = self.get_object()
        if conn.status == Connection.Status.TERMINATED:
            return Response({"detail": "connection is terminated"}, status=409)
        ser = MacSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                ser.save(connection=conn)
        except IntegrityError:
            return Response({"detail": "MAC already active on another connection"}, status=409)
        audit(request.user, "add_mac", self.entity, conn.public_id, {"mac": ser.data["mac"]})
        return Response(ser.data, status=201)
