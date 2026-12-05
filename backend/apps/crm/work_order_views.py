from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from apps.connections.models import Connection
from apps.core.services import audit
from apps.crm import work_orders as svc
from apps.crm.models import Lead, Ticket, WorkOrder
from apps.crm.selectors import work_orders_queryset
from apps.crm.serializers import (
    TechnicianSerializer,
    WorkOrderAssignSerializer,
    WorkOrderCancelSerializer,
    WorkOrderCompleteSerializer,
    WorkOrderCreateSerializer,
    WorkOrderSerializer,
)
from apps.customers.models import Customer
from common.permissions import ADMIN, NOC, SUPPORT, TECHNICIAN, HasRole

OFFICE = [ADMIN, SUPPORT, NOC]


class _Conflict(APIException):
    status_code = 409
    default_code = "conflict"


FIELD_ACTIONS = {"list", "retrieve", "start", "complete"}


class WorkOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Field service (PRD §4.3 P1). Office staff create/assign/cancel; a technician sees only
    their own work orders (others 404) and can start/complete them. Status only via actions.
    Filters: `?open=true&status=a,b&technician=me|<username>&date=YYYY-MM-DD&ticket=&lead=
    &customer=&kind=`."""

    queryset = WorkOrder.objects.none()  # for schema generation; real scope in get_queryset
    serializer_class = WorkOrderSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"

    @property
    def allowed_roles(self):
        return OFFICE + [TECHNICIAN] if self.action in FIELD_ACTIONS else OFFICE

    def get_queryset(self):
        return work_orders_queryset(self.request.query_params, self.request.user)

    def _done(self, wo, action_name, detail=None):
        audit(self.request.user, action_name, "work_order", wo.public_id, detail or {})
        return Response(self.get_serializer(self.get_queryset().get(pk=wo.pk)).data)

    def _run(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except svc.WorkOrderError as exc:
            raise _Conflict(str(exc)) from exc

    @extend_schema(request=WorkOrderCreateSerializer, responses={201: WorkOrderSerializer})
    def create(self, request):
        ser = WorkOrderCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        ticket = get_object_or_404(Ticket, public_id=d["ticket"]) if d.get("ticket") else None
        lead = get_object_or_404(Lead, pk=d["lead"]) if d.get("lead") else None
        customer = (
            get_object_or_404(Customer, public_id=d["customer"], deleted_at__isnull=True)
            if d.get("customer")
            else None
        )
        conn = (
            get_object_or_404(Connection, public_id=d["connection"])
            if d.get("connection")
            else None
        )
        wo = self._run(
            svc.create_work_order,
            d["kind"],
            by=request.user,
            ticket=ticket,
            lead=lead,
            customer=customer,
            connection=conn,
            address=d["address"],
            description=d["description"],
        )
        resp = self._done(wo, "create", {"kind": wo.kind, "wo_no": wo.wo_no})
        resp.status_code = 201
        return resp

    @extend_schema(request=WorkOrderAssignSerializer, responses=WorkOrderSerializer)
    @action(detail=True, methods=["post"])
    def assign(self, request, public_id=None):
        wo = self.get_object()
        ser = WorkOrderAssignSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        tech = svc.technicians().filter(username=ser.validated_data["technician"]).first()
        if tech is None:
            raise ValidationError({"technician": "not an active technician"})
        wo = self._run(svc.assign, wo, tech, ser.validated_data["scheduled_at"])
        return self._done(wo, "assign", {"technician": tech.username, "at": wo.scheduled_at})

    @extend_schema(request=None, responses=WorkOrderSerializer)
    @action(detail=True, methods=["post"])
    def start(self, request, public_id=None):
        return self._done(self._run(svc.start, self.get_object()), "start")

    @extend_schema(request=WorkOrderCompleteSerializer, responses=WorkOrderSerializer)
    @action(detail=True, methods=["post"])
    def complete(self, request, public_id=None):
        wo = self.get_object()
        ser = WorkOrderCompleteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        onu = None
        if ser.validated_data["onu_serial"]:
            from apps.network.models import Onu

            serial = ser.validated_data["onu_serial"].strip().upper()
            onu = Onu.objects.filter(serial=serial).first()
            if onu is None:
                raise ValidationError({"onu_serial": "unknown ONU serial"})
        wo = self._run(svc.complete, wo, ser.validated_data["result"], by=request.user, onu=onu)
        return self._done(wo, "complete", {"onu": getattr(onu, "serial", None)})

    @extend_schema(request=WorkOrderCancelSerializer, responses=WorkOrderSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, public_id=None):
        wo = self.get_object()
        ser = WorkOrderCancelSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        wo = self._run(svc.cancel, wo, ser.validated_data["reason"])
        return self._done(wo, "cancel", {"reason": wo.cancel_reason})

    @extend_schema(responses=TechnicianSerializer(many=True))
    @action(detail=False, methods=["get"], pagination_class=None)
    def technicians(self, request):
        return Response(TechnicianSerializer(svc.technicians(), many=True).data)
