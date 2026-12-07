from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.connections.models import Connection
from apps.core.services import audit
from apps.crm.attachments import AttachmentSerializer, AttachmentUploadSerializer, add_attachment
from apps.crm.models import SlaPolicy, TicketCategory
from apps.crm.selectors import leads_queryset, tickets_queryset
from apps.crm.serializers import (
    AssignSerializer,
    CommentSerializer,
    ConvertLeadSerializer,
    LeadSerializer,
    SlaPolicySerializer,
    StatusChangeSerializer,
    TicketCategorySerializer,
    TicketCreateSerializer,
    TicketSerializer,
)
from apps.crm.services import (
    add_comment,
    assign_ticket,
    change_ticket_status,
    convert_lead,
    create_ticket,
)
from apps.crm.ticket_context import TicketContextSerializer, ticket_context
from apps.customers.models import Customer
from common.permissions import ADMIN, BILLING, NOC, SUPPORT, HasRole

STAFF_ROLES = [ADMIN, BILLING, SUPPORT, NOC]


class TicketCategoryViewSet(viewsets.ModelViewSet):
    queryset = TicketCategory.objects.order_by("name")
    serializer_class = TicketCategorySerializer
    permission_classes = [HasRole]

    @property
    def allowed_roles(self):
        return STAFF_ROLES if self.request.method in ("GET", "HEAD", "OPTIONS") else [ADMIN]


class SlaPolicyViewSet(viewsets.ModelViewSet):
    queryset = SlaPolicy.objects.select_related("category").order_by("category", "priority")
    serializer_class = SlaPolicySerializer
    permission_classes = [HasRole]

    @property
    def allowed_roles(self):
        return STAFF_ROLES if self.request.method in ("GET", "HEAD", "OPTIONS") else [ADMIN]


class TicketViewSet(viewsets.ModelViewSet):
    """Ticket status/assignment only change via actions, so every change is timestamped and
    recorded in the append-only event timeline (PRD §4.3, §10.5)."""

    serializer_class = TicketSerializer
    permission_classes = [HasRole]
    allowed_roles = STAFF_ROLES
    lookup_field = "public_id"
    http_method_names = ["get", "post", "head", "options"]  # no PATCH/DELETE: use actions

    def get_queryset(self):
        p = self.request.query_params
        return tickets_queryset(
            p.get("status", ""),
            p.get("priority", ""),
            p.get("assigned_to", ""),
            p.get("customer", ""),
        )

    @extend_schema(request=TicketCreateSerializer, responses={201: TicketSerializer})
    def create(self, request, *args, **kwargs):
        ser = TicketCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        customer = get_object_or_404(Customer, public_id=data["customer"], deleted_at__isnull=True)
        connection = None
        if data.get("connection"):
            connection = get_object_or_404(Connection, public_id=data["connection"])
        ticket = create_ticket(
            customer,
            data["category"],
            data["priority"],
            by=request.user,
            connection=connection,
            body=data["body"],
        )
        audit(request.user, "create", "ticket", ticket.public_id, {"priority": ticket.priority})
        return Response(self.get_serializer(ticket).data, status=201)

    @extend_schema(request=CommentSerializer)
    @action(detail=True, methods=["post"])
    def comment(self, request, public_id=None):
        ticket = self.get_object()
        ser = CommentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        add_comment(ticket, ser.validated_data["body"], by=request.user)
        return Response(self.get_serializer(ticket).data)

    @extend_schema(
        methods=["POST"],
        request={"multipart/form-data": AttachmentUploadSerializer},
        responses=AttachmentSerializer,
    )
    @extend_schema(methods=["GET"], responses=AttachmentSerializer(many=True))
    @action(detail=True, methods=["get", "post"], parser_classes=[MultiPartParser, JSONParser])
    def attachments(self, request, public_id=None):
        ticket = self.get_object()
        if request.method == "GET":
            qs = ticket.attachments.select_related("uploaded_by").order_by("-created_at")
            return Response(AttachmentSerializer(qs, many=True).data)
        ser = AttachmentUploadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        att = add_attachment(ticket, ser.validated_data["file"], request.user)
        audit(
            request.user,
            "attach",
            "ticket",
            ticket.public_id,
            {"attachment": att.public_id, "size": att.size},
        )
        return Response(AttachmentSerializer(att).data, status=201)

    @extend_schema(responses=TicketContextSerializer)
    @action(detail=True, methods=["get"])
    def context(self, request, public_id=None):
        return Response(TicketContextSerializer(ticket_context(self.get_object())).data)

    @extend_schema(request=AssignSerializer)
    @action(detail=True, methods=["post"])
    def assign(self, request, public_id=None):
        ticket = self.get_object()
        ser = AssignSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        assign_ticket(ticket, ser.validated_data["assigned_to"], by=request.user)
        audit(
            request.user,
            "assign",
            "ticket",
            ticket.public_id,
            {"assigned_to": getattr(ser.validated_data["assigned_to"], "username", None)},
        )
        return Response(self.get_serializer(ticket).data)

    @extend_schema(request=StatusChangeSerializer)
    @action(detail=True, methods=["post"])
    def status(self, request, public_id=None):
        ticket = self.get_object()
        ser = StatusChangeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            change_ticket_status(
                ticket,
                ser.validated_data["status"],
                by=request.user,
                reason=ser.validated_data["reason"],
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=409)
        audit(
            request.user,
            "status",
            "ticket",
            ticket.public_id,
            {"status": ser.validated_data["status"]},
        )
        return Response(self.get_serializer(ticket).data)


class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [HasRole]
    allowed_roles = STAFF_ROLES
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        p = self.request.query_params
        return leads_queryset(p.get("search", ""), p.get("status", ""))

    @extend_schema(request=ConvertLeadSerializer, responses={200: LeadSerializer})
    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        lead = self.get_object()
        ser = ConvertLeadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        customer = get_object_or_404(Customer, public_id=ser.validated_data["customer"])
        convert_lead(lead, customer, by=request.user)
        audit(request.user, "convert", "lead", lead.pk, {"customer": str(customer.public_id)})
        return Response(self.get_serializer(lead).data)
