from rest_framework import serializers

from apps.accounts.models import User
from apps.connections.models import Connection
from apps.crm.models import (
    CallLog,
    Lead,
    SlaPolicy,
    Ticket,
    TicketCategory,
    TicketEvent,
    WorkOrder,
)
from apps.customers.models import Customer


class TicketCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketCategory
        fields = ["id", "name"]


class SlaPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = SlaPolicy
        fields = ["id", "category", "priority", "response_min", "resolve_min"]


class TicketEventSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", read_only=True, default=None)

    class Meta:
        model = TicketEvent
        fields = ["id", "event_type", "body", "actor", "created_at"]
        read_only_fields = fields


class TicketSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.SlugRelatedField(slug_field="public_id", queryset=Customer.objects.all())
    connection = serializers.SlugRelatedField(
        slug_field="public_id", required=False, allow_null=True, queryset=Connection.objects.all()
    )
    assigned_to = serializers.SlugRelatedField(
        slug_field="username", queryset=User.objects.all(), required=False, allow_null=True
    )
    events = TicketEventSerializer(many=True, read_only=True)
    incident = serializers.IntegerField(source="incident_id", read_only=True, allow_null=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "ticket_no",
            "customer",
            "connection",
            "category",
            "priority",
            "status",
            "assigned_to",
            "sla_due_at",
            "opened_at",
            "closed_at",
            "incident",
            "events",
        ]
        read_only_fields = ["ticket_no", "status", "sla_due_at", "opened_at", "closed_at"]


class TicketCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    connection = serializers.UUIDField(required=False, allow_null=True)
    category = serializers.PrimaryKeyRelatedField(queryset=TicketCategory.objects.all())
    priority = serializers.ChoiceField(
        choices=Ticket.Priority.choices, default=Ticket.Priority.MEDIUM
    )
    body = serializers.CharField(required=False, allow_blank=True, default="")


class CommentSerializer(serializers.Serializer):
    body = serializers.CharField()


class AssignSerializer(serializers.Serializer):
    assigned_to = serializers.SlugRelatedField(
        slug_field="username", queryset=User.objects.all(), allow_null=True
    )


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class LeadSerializer(serializers.ModelSerializer):
    assigned_to = serializers.SlugRelatedField(
        slug_field="username", queryset=User.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = Lead
        fields = [
            "id",
            "name",
            "phone",
            "zone",
            "source",
            "status",
            "assigned_to",
            "converted_customer",
        ]
        read_only_fields = ["status", "converted_customer"]


class ConvertLeadSerializer(serializers.Serializer):
    customer = serializers.UUIDField()


class WorkOrderSerializer(serializers.ModelSerializer):
    """Everything a technician needs on site, so field staff never need the customer APIs."""

    id = serializers.UUIDField(source="public_id", read_only=True)
    ticket = serializers.UUIDField(source="ticket.public_id", read_only=True, default=None)
    ticket_no = serializers.CharField(source="ticket.ticket_no", read_only=True, default=None)
    lead_name = serializers.CharField(source="lead.name", read_only=True, default=None)
    lead_phone = serializers.CharField(source="lead.phone", read_only=True, default=None)
    customer = serializers.UUIDField(source="customer.public_id", read_only=True, default=None)
    customer_name = serializers.CharField(source="customer.name", read_only=True, default=None)
    customer_code = serializers.CharField(
        source="customer.customer_code", read_only=True, default=None
    )
    customer_phone = serializers.CharField(source="customer.phone", read_only=True, default=None)
    connection = serializers.UUIDField(source="connection.public_id", read_only=True, default=None)
    pppoe_username = serializers.CharField(
        source="connection.pppoe_username", read_only=True, default=None
    )
    onu_serial = serializers.CharField(source="onu.serial", read_only=True, default=None)
    technician = serializers.CharField(source="technician.username", read_only=True, default=None)
    created_by = serializers.CharField(source="created_by.username", read_only=True, default=None)

    class Meta:
        model = WorkOrder
        fields = [
            "id",
            "wo_no",
            "kind",
            "status",
            "ticket",
            "ticket_no",
            "lead",
            "lead_name",
            "lead_phone",
            "customer",
            "customer_name",
            "customer_code",
            "customer_phone",
            "connection",
            "pppoe_username",
            "onu_serial",
            "technician",
            "scheduled_at",
            "address",
            "description",
            "result",
            "cancel_reason",
            "created_by",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields


class WorkOrderCreateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=WorkOrder.Kind.choices)
    ticket = serializers.UUIDField(required=False, allow_null=True)
    lead = serializers.IntegerField(required=False, allow_null=True)
    customer = serializers.UUIDField(required=False, allow_null=True)
    connection = serializers.UUIDField(required=False, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class WorkOrderAssignSerializer(serializers.Serializer):
    technician = serializers.CharField()
    scheduled_at = serializers.DateTimeField()


class WorkOrderCompleteSerializer(serializers.Serializer):
    result = serializers.CharField()
    onu_serial = serializers.CharField(required=False, allow_blank=True, default="")


class WorkOrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255)


class TechnicianSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name"]


class CallLogSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.SlugRelatedField(
        slug_field="public_id", queryset=Customer.objects.filter(deleted_at__isnull=True)
    )
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    created_by = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = CallLog
        fields = [
            "id",
            "customer",
            "customer_name",
            "customer_phone",
            "direction",
            "summary",
            "follow_up_at",
            "follow_up_done_at",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["follow_up_done_at", "created_at"]


class TimelineItemSerializer(serializers.Serializer):
    at = serializers.DateTimeField()
    kind = serializers.CharField()
    title = serializers.CharField()
    detail = serializers.CharField(allow_blank=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    link = serializers.CharField(allow_blank=True)
