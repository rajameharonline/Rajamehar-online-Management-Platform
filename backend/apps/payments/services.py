"""Record payments: allocate to oldest unpaid invoices, post ledger, update invoice status."""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.billing.models import Invoice, LedgerEntry
from apps.billing.services import post_ledger
from apps.connections.services import restore_paid
from apps.payments.models import Allocation, Payment


@transaction.atomic
def record_payment(
    customer, amount: Decimal, method: str, received_by=None, idempotency_key=None
) -> Payment:
    if amount <= 0:
        raise ValueError("Payment amount must be positive")
    if idempotency_key:
        existing = Payment.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return existing
    payment = Payment.objects.create(
        customer=customer,
        method=method,
        amount=amount,
        received_by=received_by,
        status=Payment.Status.SUCCESS,
        paid_at=timezone.now(),
        idempotency_key=idempotency_key,
    )
    remaining = amount
    open_invoices = (
        Invoice.objects.select_for_update()
        .filter(customer=customer, status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIAL])
        .order_by("period_month")
    )
    for inv in open_invoices:
        if remaining <= 0:
            break
        part = min(remaining, inv.total - inv.paid_amount)
        Allocation.objects.create(payment=payment, invoice=inv, amount=part)
        inv.paid_amount += part
        inv.status = Invoice.Status.PAID if inv.paid_amount >= inv.total else Invoice.Status.PARTIAL
        inv.save(update_fields=["paid_amount", "status", "updated_at"])
        remaining -= part
    post_ledger(customer, LedgerEntry.Type.PAYMENT, "payments_payment", payment.pk, credit=amount)
    restore_paid(timezone.localdate(), customer=customer)  # PRD §4.2: auto-restore on payment
    return payment
