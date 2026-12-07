"""CRM: leads, tickets, SLA (PRD §4.3, §10.5). Ticket events are an append-only timeline."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import AppendOnlyModel, PublicIdModel, TimeStampedModel
from common.uploads import ticket_file_path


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


class WorkOrder(PublicIdModel, TimeStampedModel):
    """PRD §10.5 crm_work_order: field job (survey/install/repair) for a technician. Linked to a
    ticket (repair), a lead (survey/install from the sales pipeline) and/or a customer.
    Status changes only through `apps.crm.work_orders` (each audited).
    Deviation: `survey` kind added for the lead "সার্ভে" step (PRD §4.3 P0)."""

    class Kind(models.TextChoices):
        SURVEY = "survey"
        INSTALL = "install"
        REPAIR = "repair"

    class Status(models.TextChoices):
        PENDING = "pending"
        SCHEDULED = "scheduled"
        IN_PROGRESS = "in_progress"
        DONE = "done"
        CANCELLED = "cancelled"

    wo_no = models.CharField(max_length=30, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    ticket = models.ForeignKey(
        Ticket, null=True, blank=True, on_delete=models.PROTECT, related_name="work_orders"
    )
    lead = models.ForeignKey(
        Lead, null=True, blank=True, on_delete=models.PROTECT, related_name="work_orders"
    )
    customer = models.ForeignKey(
        "customers.Customer",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="work_orders",
    )
    connection = models.ForeignKey(
        "connections.Connection",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="work_orders",
    )
    onu = models.ForeignKey(
        "network.Onu", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="work_orders",
    )
    scheduled_at = models.DateTimeField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    result = models.TextField(blank=True)
    cancel_reason = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["technician", "status"]),
            models.Index(fields=["status", "scheduled_at"]),
        ]


class CallLog(PublicIdModel, TimeStampedModel):
    """PRD §4.3 P1 কল লগ + ফলো-আপ রিমাইন্ডার. The call itself is never edited; only the follow-up
    is marked done once (`follow_up_done_at`)."""

    class Direction(models.TextChoices):
        INBOUND = "inbound"
        OUTBOUND = "outbound"

    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT, related_name="calls"
    )
    direction = models.CharField(max_length=8, choices=Direction.choices)
    summary = models.TextField()
    follow_up_at = models.DateTimeField(null=True, blank=True)
    follow_up_done_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        indexes = [
            models.Index(fields=["customer", "-created_at"]),
            models.Index(fields=["created_by", "follow_up_at"]),
        ]


class TicketAttachment(PublicIdModel):
    """File on a ticket (PRD §4.3 "নোট/অ্যাটাচমেন্ট"). Never deleted: part of the ticket record."""

    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="attachments")
    file = models.FileField(upload_to=ticket_file_path, max_length=200)
    original_name = models.CharField(max_length=150)
    content_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(default=timezone.now)
