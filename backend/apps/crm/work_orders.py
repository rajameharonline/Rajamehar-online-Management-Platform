"""Field service work orders (PRD §4.3 P1, §10.5 crm_work_order).

pending → scheduled (assign) → in_progress (start) → done (complete); any open state → cancelled.
Every transition is audited by the caller (view). Side effects on completion:
- repair linked to a ticket: a comment with the result on the ticket timeline (ticket stays open;
  support closes it after confirming with the customer);
- survey linked to a new lead: lead → surveyed;
- install/repair with an ONU serial: the ONU is bound to the work order's connection, but only if
  that ONU is not bound to anything yet — a technician can never move another customer's ONU.
"""

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.crm.models import Lead, WorkOrder
from apps.crm.services import CLOSED_STATUSES, add_comment
from common.permissions import TECHNICIAN

S = WorkOrder.Status
OPEN = {S.PENDING, S.SCHEDULED, S.IN_PROGRESS}


class WorkOrderError(ValueError):
    """Business-rule refusal (HTTP 409)."""


def technicians():
    return User.objects.filter(is_active=True, roles__name=TECHNICIAN).order_by("username")


@transaction.atomic
def create_work_order(
    kind, *, by, ticket=None, lead=None, customer=None, connection=None, address="", description=""
) -> WorkOrder:
    if ticket is not None:
        if ticket.status in CLOSED_STATUSES:
            raise WorkOrderError("ticket is closed")
        customer = customer or ticket.customer
        connection = connection or ticket.connection
    if lead is not None and lead.converted_customer_id and customer is None:
        customer = lead.converted_customer
    if ticket is None and lead is None and customer is None:
        raise WorkOrderError("a ticket, lead or customer is required")
    if connection is not None and customer is not None and connection.customer_id != customer.pk:
        raise WorkOrderError("connection does not belong to the customer")
    if not address and customer is not None:
        address = (customer.address or "")[:255]
    now = timezone.now()
    wo = WorkOrder.objects.create(
        wo_no=f"tmp-{now.timestamp()}",
        kind=kind,
        ticket=ticket,
        lead=lead,
        customer=customer,
        connection=connection,
        address=address,
        description=description,
        created_by=by,
    )
    wo.wo_no = f"WO-{now:%Y%m}-{wo.pk:06d}"
    wo.save(update_fields=["wo_no"])
    return wo


def _locked(wo: WorkOrder) -> WorkOrder:
    return WorkOrder.objects.select_for_update().get(pk=wo.pk)


@transaction.atomic
def assign(wo: WorkOrder, technician: User, scheduled_at) -> WorkOrder:
    wo = _locked(wo)
    if wo.status not in (S.PENDING, S.SCHEDULED):
        raise WorkOrderError(f"cannot assign a work order that is {wo.status}")
    if not technicians().filter(pk=technician.pk).exists():
        raise WorkOrderError("user is not an active technician")
    wo.technician, wo.scheduled_at, wo.status = technician, scheduled_at, S.SCHEDULED
    wo.save(update_fields=["technician", "scheduled_at", "status", "updated_at"])
    return wo


@transaction.atomic
def start(wo: WorkOrder) -> WorkOrder:
    wo = _locked(wo)
    if wo.status != S.SCHEDULED:
        raise WorkOrderError(f"cannot start a work order that is {wo.status}")
    wo.status, wo.started_at = S.IN_PROGRESS, timezone.now()
    wo.save(update_fields=["status", "started_at", "updated_at"])
    return wo


@transaction.atomic
def complete(wo: WorkOrder, result: str, *, by, onu=None) -> WorkOrder:
    wo = _locked(wo)
    if wo.status != S.IN_PROGRESS:
        raise WorkOrderError(f"cannot complete a work order that is {wo.status}")
    if onu is not None:
        from apps.network.models import Onu

        onu = Onu.objects.select_for_update().get(pk=onu.pk)
        if onu.connection_id not in (None, wo.connection_id):
            raise WorkOrderError("ONU is already bound to another connection")
        if wo.connection_id is None:
            raise WorkOrderError("work order has no connection to bind the ONU to")
        if onu.connection_id is None:
            onu.connection_id = wo.connection_id
            onu.save(update_fields=["connection", "updated_at"])
        wo.onu = onu
    wo.status, wo.result, wo.completed_at = S.DONE, result, timezone.now()
    wo.save(update_fields=["status", "result", "completed_at", "onu", "updated_at"])
    if wo.ticket_id and wo.ticket.status not in CLOSED_STATUSES:
        add_comment(wo.ticket, f"{wo.wo_no} সম্পন্ন: {result}", by=by)
    if wo.kind == WorkOrder.Kind.SURVEY and wo.lead_id and wo.lead.status == Lead.Status.NEW:
        Lead.objects.filter(pk=wo.lead_id).update(status=Lead.Status.SURVEYED)
    return wo


@transaction.atomic
def cancel(wo: WorkOrder, reason: str) -> WorkOrder:
    wo = _locked(wo)
    if wo.status not in OPEN:
        raise WorkOrderError(f"cannot cancel a work order that is {wo.status}")
    wo.status, wo.cancel_reason = S.CANCELLED, reason[:255]
    wo.save(update_fields=["status", "cancel_reason", "updated_at"])
    return wo
