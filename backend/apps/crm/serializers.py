from rest_framework import serializers

from apps.accounts.models import User
from apps.connections.models import Connection
from apps.crm.models import Lead, SlaPolicy, Ticket, TicketCategory, TicketEvent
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
