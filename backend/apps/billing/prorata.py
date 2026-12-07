"""Mid-month plan upgrade/downgrade with pro-rata billing (PRD §4.1 P0).

The cycle's regular invoice was issued in advance at the old plan's price. For the days left in
the connection's billing cycle (today included, see billing.cycles) the customer owes the
difference between the new and old price, VAT included at each price's own rate:
- upgrade: a separate `prorata` invoice, issued now, so payments/dues/auto-suspend treat it like
  any bill;
- downgrade: a `credit_note` adjustment on the regular invoice, which (like every credit) only
  reaches the ledger once another admin approves it;
- no regular invoice this month yet (pending connection, invoice not generated): nothing to
  pro-rate — the next monthly invoice simply uses the new plan.
Invoices and ledger rows are never edited.
"""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.billing.cycles import cycle_for
from apps.billing.models import Invoice, InvoiceLine, LedgerEntry
from apps.billing.services import CENT, DUE_DAYS, create_adjustment, post_ledger
from apps.connections.models import Connection, PlanChange
from apps.plans.selectors import price_on

CHANGEABLE = (Connection.Status.PENDING, Connection.Status.ACTIVE, Connection.Status.SUSPENDED)


class PlanChangeError(Exception):
    pass


def quote(connection: Connection, new_plan, today=None) -> dict:
    """What a change to `new_plan` today would bill; read-only (used for the preview)."""
    today = today or timezone.localdate()
    cycle = cycle_for(connection.billing_day, today)
    days = cycle.days
    remaining = (cycle.end - today).days + 1
    new_price = price_on(new_plan, today)
    if new_price is None:
        raise PlanChangeError("new plan has no price for today")
    regular = Invoice.objects.filter(
        connection=connection, period_month=cycle.key, kind=Invoice.Kind.REGULAR
    ).exclude(status=Invoice.Status.VOID)
    invoice = regular.first()
    net = vat = Decimal("0")
    if invoice is not None:
        old_price = price_on(connection.plan, today)
        if old_price is None:
            raise PlanChangeError("current plan has no price for today")
        share = Decimal(remaining) / Decimal(days)
        net = ((new_price.price - old_price.price) * share).quantize(CENT, ROUND_HALF_UP)
        vat = (
            (new_price.price * new_price.vat_pct - old_price.price * old_price.vat_pct)
            / 100
            * share
        ).quantize(CENT, ROUND_HALF_UP)
    return {
        "cycle": cycle,
        "regular_invoice": invoice,
        "new_price": new_price,
        "days_remaining": remaining,
        "days_in_month": days,
        "net": net,
        "vat": vat,
        "total": net + vat,
    }


@transaction.atomic
def change_plan(connection: Connection, new_plan, reason: str, by=None, today=None) -> PlanChange:
    from apps.connections.provisioning import enqueue_sync

    today = today or timezone.localdate()
    conn = Connection.objects.select_for_update().select_related("plan").get(pk=connection.pk)
    if conn.status not in CHANGEABLE:
        raise PlanChangeError(f"cannot change the plan of a {conn.status} connection")
    if new_plan.pk == conn.plan_id:
        raise PlanChangeError("connection is already on this plan")
    if not new_plan.is_active or new_plan.deleted_at is not None:
        raise PlanChangeError("plan is not active")
    q = quote(conn, new_plan, today)
    label = f"{conn.plan.name} -> {new_plan.name} ({q['days_remaining']}/{q['days_in_month']} days)"
    invoice = adjustment = None
    if q["total"] > 0:
        month = q["cycle"].key
        n = Invoice.objects.filter(connection=conn, kind=Invoice.Kind.PRORATA).count() + 1
        invoice = Invoice.objects.create(
            invoice_no=f"INV-{month:%Y%m}-{conn.pk:08d}-P{n}",
            customer=conn.customer,
            connection=conn,
            period_month=month,
            kind=Invoice.Kind.PRORATA,
            subtotal=q["net"],
            vat=q["vat"],
            total=q["total"],
            due_date=today + timedelta(days=DUE_DAYS),
        )
        InvoiceLine.objects.create(
            invoice=invoice,
            description=f"Plan upgrade pro-rata: {label}"[:200],
            plan_price=q["new_price"],
            unit_price=q["net"],
            amount=q["net"],
        )
        post_ledger(
            conn.customer,
            LedgerEntry.Type.INVOICE,
            "billing_invoice",
            invoice.pk,
            debit=invoice.total,
        )
    elif q["total"] < 0:
        adjustment = create_adjustment(
            q["regular_invoice"],
            "credit_note",
            -q["total"],
            f"Plan downgrade pro-rata: {label}"[:200],
            by,
        )
    change = PlanChange.objects.create(
        connection=conn,
        from_plan=conn.plan,
        to_plan=new_plan,
        days_remaining=q["days_remaining"],
        days_in_month=q["days_in_month"],
        prorata_amount=q["total"],
        invoice=invoice,
        adjustment=adjustment,
        reason=reason,
        changed_by=by,
    )
    conn.plan = new_plan
    conn.save(update_fields=["plan", "updated_at"])
    if conn.status in (Connection.Status.ACTIVE, Connection.Status.SUSPENDED):
        enqueue_sync(conn)  # new speed profile on the NAS/RADIUS
    return change
