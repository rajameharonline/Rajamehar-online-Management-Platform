"""CRM: leads, tickets, SLA (PRD §4.3, §10.5). Ticket events are an append-only timeline."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import AppendOnlyModel, PublicIdModel, TimeStampedModel


class Lead(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new"
        SURVEYED = "surveyed"
        CONVERTED = "converted"
        REJECTED = "rejected"

    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    zone = models.ForeignKey("customers.Zone", null=True, blank=True, on_delete=models.PROTECT)
    source = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="leads",
    )
    converted_customer = models.ForeignKey(
        "customers.Customer", null=True, blank=True, on_delete=models.PROTECT
    )

    class Meta:
        indexes = [models.Index(fields=["status", "assigned_to"])]


class TicketCategory(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self) -> str:
        return self.name


class SlaPolicy(TimeStampedModel):
    class Priority(models.TextChoices):
        LOW = "low"
        MEDIUM = "medium"
        HIGH = "high"
        CRITICAL = "critical"

    category = models.ForeignKey(
        TicketCategory, on_delete=models.PROTECT, related_name="sla_policies"
    )
    priority = models.CharField(max_length=10, choices=Priority.choices)
    response_min = models.PositiveIntegerField()
    resolve_min = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["category", "priority"], name="uniq_sla")]


class Ticket(PublicIdModel, TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "open"
        IN_PROGRESS = "in_progress"
        ESCALATED = "escalated"
        RESOLVED = "resolved"
        CLOSED = "closed"

    Priority = SlaPolicy.Priority

    ticket_no = models.CharField(max_length=30, unique=True)
    # null only for an outage master ticket (one ticket for every affected customer, PRD §5.2);
    # staff-created tickets always need a customer (enforced by TicketCreateSerializer)
    customer = models.ForeignKey(
        "customers.Customer",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    incident = models.ForeignKey(
        "monitoring.Incident",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    connection = models.ForeignKey(
        "connections.Connection",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    category = models.ForeignKey(TicketCategory, on_delete=models.PROTECT)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.OPEN, db_index=True
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    sla_due_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["assigned_to", "status"]),
            models.Index(fields=["customer"]),
        ]


class TicketEvent(AppendOnlyModel):
    class Type(models.TextChoices):
        COMMENT = "comment"
        STATUS = "status"
        ASSIGN = "assign"
        CALL = "call"

    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    event_type = models.CharField(max_length=10, choices=Type.choices)
    body = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["ticket", "created_at"])]
