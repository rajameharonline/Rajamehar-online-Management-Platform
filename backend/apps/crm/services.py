"""Ticket lifecycle: every status/assignment change is recorded as an append-only event,
and the SLA due time is computed from the matching policy (category, priority)."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.crm.models import SlaPolicy, Ticket, TicketEvent

CLOSED_STATUSES = {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}


def _sla_due_at(category_id, priority: str, opened_at):
    policy = SlaPolicy.objects.filter(category_id=category_id, priority=priority).first()
    return opened_at + timedelta(minutes=policy.resolve_min) if policy else None


@transaction.atomic
def create_ticket(customer, category, priority, by=None, connection=None, body="") -> Ticket:
    opened_at = timezone.now()
    ticket = Ticket.objects.create(
        ticket_no=f"TKT-{opened_at:%Y%m}-{customer.pk:06d}{Ticket.objects.count() + 1:04d}",
        customer=customer,
        connection=connection,
        category=category,
        priority=priority,
        opened_at=opened_at,
        sla_due_at=_sla_due_at(category.pk, priority, opened_at),
    )
    TicketEvent.objects.create(
        ticket=ticket, actor=by, event_type=TicketEvent.Type.COMMENT, body=body or "Ticket opened"
    )
    return ticket


@transaction.atomic
def add_comment(ticket: Ticket, body: str, by=None) -> TicketEvent:
    return TicketEvent.objects.create(
        ticket=ticket, actor=by, event_type=TicketEvent.Type.COMMENT, body=body
    )


@transaction.atomic
def assign_ticket(ticket: Ticket, assignee, by=None) -> Ticket:
    if ticket.assigned_to_id == getattr(assignee, "pk", None):
        return ticket
    TicketEvent.objects.create(
        ticket=ticket,
        actor=by,
        event_type=TicketEvent.Type.ASSIGN,
        body=f"Assigned to {assignee.username if assignee else 'nobody'}",
    )
    ticket.assigned_to = assignee
    ticket.save(update_fields=["assigned_to", "updated_at"])
    return ticket


@transaction.atomic
def change_ticket_status(ticket: Ticket, to_status: str, by=None, reason: str = "") -> Ticket:
    if ticket.status == to_status:
        return ticket
    if ticket.status in CLOSED_STATUSES:
        raise ValueError(f"Ticket {ticket.ticket_no} is already closed")
    TicketEvent.objects.create(
        ticket=ticket,
        actor=by,
        event_type=TicketEvent.Type.STATUS,
        body=f"{ticket.status} -> {to_status}" + (f": {reason}" if reason else ""),
    )
    ticket.status = to_status
    if to_status in CLOSED_STATUSES and ticket.closed_at is None:
        ticket.closed_at = timezone.now()
    ticket.save(update_fields=["status", "closed_at", "updated_at"])
    return ticket


@transaction.atomic
def convert_lead(lead, customer, by=None):
    from apps.crm.models import Lead

    lead.status = Lead.Status.CONVERTED
    lead.converted_customer = customer
    lead.save(update_fields=["status", "converted_customer", "updated_at"])
    return lead
