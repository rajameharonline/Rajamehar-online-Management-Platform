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
    """Manual (cash/bank) payment that is successful immediately."""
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
        status=Payment.Status.PENDING,
        idempotency_key=idempotency_key,
    )
    return settle_payment(payment)


@transaction.atomic
def settle_payment(payment: Payment, gateway_verified: bool = False) -> Payment:
    """Mark a payment successful and apply it. Idempotent: a settled payment is returned as-is.
    `gateway_verified` lets a gateway-confirmed payment settle even if we had timed it out."""
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == Payment.Status.SUCCESS:
        return payment
    settleable = {Payment.Status.PENDING} | ({Payment.Status.FAILED} if gateway_verified else set())
    if payment.status not in settleable:
        raise ValueError(f"Cannot settle a {payment.status} payment")
    payment.status = Payment.Status.SUCCESS
    payment.paid_at = timezone.now()
    payment.save(update_fields=["status", "paid_at", "updated_at"])
    _allocate(payment)
    post_ledger(
        payment.customer,
        LedgerEntry.Type.PAYMENT,
        "payments_payment",
        payment.pk,
        credit=payment.amount,
    )
    restore_paid(timezone.localdate(), customer=payment.customer)  # PRD §4.2: auto-restore
    from apps.notifications.customer import payment_received

    payment_received(payment)
    return payment


def _allocate(payment: Payment) -> None:
    """Spread the amount over the oldest open invoices; any remainder stays as advance credit."""
    remaining = payment.amount
    open_invoices = (
        Invoice.objects.select_for_update()
        .filter(
            customer=payment.customer, status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIAL]
        )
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


def fail_payment(payment: Payment, note: str = "") -> None:
    updated = Payment.objects.filter(pk=payment.pk, status=Payment.Status.PENDING).update(
        status=Payment.Status.FAILED, note=note[:200], updated_at=timezone.now()
    )
    if updated:
        payment.status, payment.note = Payment.Status.FAILED, note[:200]
