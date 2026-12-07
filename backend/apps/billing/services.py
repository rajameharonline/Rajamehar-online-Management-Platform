"""Invoice generation and ledger posting. All money in Decimal; writes are atomic."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.billing.models import Adjustment, Invoice, InvoiceLine, LedgerEntry
from apps.billing.selectors import current_balance
from apps.connections.models import Connection
from apps.plans.selectors import price_on

CENT = Decimal("0.01")
DUE_DAYS = 10


def post_ledger(customer, entry_type, ref_table, ref_id, debit=Decimal("0"), credit=Decimal("0")):
    balance = current_balance(customer) + debit - credit
    return LedgerEntry.objects.create(
        customer=customer,
        entry_type=entry_type,
        ref_table=ref_table,
        ref_id=ref_id,
        debit=debit,
        credit=credit,
        balance_after=balance,
    )


@transaction.atomic
def generate_invoice(connection: Connection, month: date) -> tuple[Invoice, bool]:
    """Create the invoice for (connection, month); returns (invoice, created). Idempotent."""
    month = month.replace(day=1)
    regular = Invoice.objects.filter(kind=Invoice.Kind.REGULAR)
    existing = regular.filter(connection=connection, period_month=month).first()
    if existing:
        return existing, False
    price = price_on(connection.plan, month)
    if price is None:
        raise ValueError(f"No price for plan {connection.plan_id} on {month}")
    vat = (price.price * price.vat_pct / 100).quantize(CENT, ROUND_HALF_UP)
    try:
        with transaction.atomic():
            invoice = Invoice.objects.create(
                invoice_no=f"INV-{month:%Y%m}-{connection.pk:08d}",
                customer=connection.customer,
                connection=connection,
                period_month=month,
                subtotal=price.price,
                vat=vat,
                total=price.price + vat,
                due_date=month + timedelta(days=DUE_DAYS),
            )
    except IntegrityError:  # concurrent run created it first
        return regular.get(connection=connection, period_month=month), False
    InvoiceLine.objects.create(
        invoice=invoice,
        description=f"{connection.plan.name} {month:%Y-%m}",
        plan_price=price,
        unit_price=price.price,
        amount=price.price,
    )
    post_ledger(
        connection.customer,
        LedgerEntry.Type.INVOICE,
        "billing_invoice",
        invoice.pk,
        debit=invoice.total,
    )
    return invoice, True


def create_adjustment(
    invoice: Invoice, kind: str, amount: Decimal, reason: str, created_by
) -> Adjustment:
    """Propose a billing correction; it has no effect on the balance until `approve_adjustment`."""
    if amount <= 0:
        raise ValueError("Adjustment amount must be positive")
    return Adjustment.objects.create(
        customer=invoice.customer,
        invoice=invoice,
        kind=kind,
        amount=amount,
        reason=reason,
        created_by=created_by,
    )


@transaction.atomic
def approve_adjustment(adjustment: Adjustment, approved_by) -> Adjustment:
    """Approval mandatory (PRD §10.4): only once approved does it post to the ledger."""
    adjustment = Adjustment.objects.select_for_update().get(pk=adjustment.pk)
    if adjustment.approved_by_id:
        raise ValueError("Adjustment already approved")
    adjustment.approved_by = approved_by
    adjustment.approved_at = timezone.now()
    adjustment.save(update_fields=["approved_by", "approved_at", "updated_at"])
    is_credit = adjustment.kind in Adjustment.CREDIT_KINDS
    post_ledger(
        adjustment.customer,
        LedgerEntry.Type.ADJUSTMENT,
        "billing_adjustment",
        adjustment.pk,
        credit=adjustment.amount if is_credit else Decimal("0"),
        debit=Decimal("0") if is_credit else adjustment.amount,
    )
    return adjustment


def generate_monthly_invoices(month: date) -> int:
    """Bulk run for all active connections; safe to re-run."""
    created = 0
    for conn in Connection.objects.filter(status=Connection.Status.ACTIVE).select_related(
        "plan", "customer"
    ):
        _, was_created = generate_invoice(conn, month)
        created += was_created
    return created
