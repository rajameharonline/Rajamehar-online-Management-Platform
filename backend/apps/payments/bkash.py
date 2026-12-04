"""bKash checkout flow. The callback is untrusted: success is decided only by Execute/Query
results from bKash, with amount and invoice number checked against our record."""

from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.payments.models import GatewayTxn, Payment
from apps.payments.services import fail_payment, settle_payment
from integrations.bkash.client import BkashClient, BkashError, BkashTimeout


def start_checkout(customer, amount: Decimal, idempotency_key: str, by=None) -> GatewayTxn:
    existing = GatewayTxn.objects.filter(payment__idempotency_key=idempotency_key).first()
    if existing:
        return existing
    with transaction.atomic():
        payment = Payment.objects.create(
            customer=customer,
            method=Payment.Method.BKASH,
            amount=amount,
            received_by=by,
            status=Payment.Status.PENDING,
            idempotency_key=idempotency_key,
        )
        txn = GatewayTxn.objects.create(
            payment=payment, amount=amount, merchant_invoice_no=f"RM{payment.public_id.hex[:20]}"
        )
    try:
        data = BkashClient().create_payment(
            f"{amount:.2f}",
            txn.merchant_invoice_no,
            customer.customer_code,
            settings.BKASH_CALLBACK_URL,
        )
    except (BkashError, BkashTimeout) as exc:
        _close(txn, GatewayTxn.Status.FAILED, {"error": str(exc)})
        raise
    txn.bkash_payment_id = data["paymentID"]
    txn.raw_request = {"amount": f"{amount:.2f}", "merchantInvoiceNumber": txn.merchant_invoice_no}
    txn.raw_response = {"create": data}
    txn.save(update_fields=["bkash_payment_id", "raw_request", "raw_response", "updated_at"])
    return txn


def handle_callback(payment_id: str, status: str) -> GatewayTxn | None:
    """Called from bKash redirect. Only 'success' triggers Execute; everything else fails."""
    txn = GatewayTxn.objects.filter(bkash_payment_id=payment_id).first()
    if txn is None:
        return None
    if txn.status != GatewayTxn.Status.INITIATED:
        return txn  # already processed (replayed callback)
    if status != "success":
        _close(
            txn,
            GatewayTxn.Status.CANCELLED if status == "cancel" else GatewayTxn.Status.FAILED,
            {"callback_status": status},
        )
        return txn
    try:
        data = BkashClient().execute_payment(payment_id)
    except BkashTimeout:
        _mark(txn, GatewayTxn.Status.UNKNOWN, {"execute": "timeout"})
        return resolve(txn)  # try once now; the periodic job retries later
    except BkashError as exc:
        _close(txn, GatewayTxn.Status.FAILED, {"execute_error": str(exc)})
        return txn
    return _apply_result(txn, data, "execute")


def resolve(txn: GatewayTxn) -> GatewayTxn:
    """Ask bKash for the final status of an uncertain transaction."""
    try:
        data = BkashClient().query_payment(txn.bkash_payment_id)
    except (BkashTimeout, BkashError):
        return txn
    return _apply_result(txn, data, "query")


def _apply_result(txn: GatewayTxn, data: dict, stage: str) -> GatewayTxn:
    status = data.get("transactionStatus")
    if status == "Completed":
        if (
            Decimal(data.get("amount", "0")) != txn.amount
            or data.get("merchantInvoiceNumber", txn.merchant_invoice_no) != txn.merchant_invoice_no
        ):
            _close(txn, GatewayTxn.Status.FAILED, {stage: data, "error": "amount/invoice mismatch"})
            return txn
        with transaction.atomic():
            locked = GatewayTxn.objects.select_for_update().get(pk=txn.pk)
            if locked.status == GatewayTxn.Status.COMPLETED:
                return locked
            locked.trx_id = data.get("trxID")
            locked.status = GatewayTxn.Status.COMPLETED
            locked.verified_at = timezone.now()
            locked.raw_response = {**locked.raw_response, stage: data}
            locked.save()
            settle_payment(locked.payment, gateway_verified=True)
        return locked
    if status in ("Initiated", "Pending Authorized", None):
        _mark(txn, GatewayTxn.Status.UNKNOWN, {stage: data})
        return txn
    _close(txn, GatewayTxn.Status.FAILED, {stage: data})  # Failed / Cancelled / Expired
    return txn


def _mark(txn: GatewayTxn, status: str, raw: dict) -> None:
    txn.status = status
    txn.raw_response = {**txn.raw_response, **raw}
    txn.save(update_fields=["status", "raw_response", "updated_at"])


def _close(txn: GatewayTxn, status: str, raw: dict) -> None:
    with transaction.atomic():
        _mark(txn, status, raw)
        fail_payment(txn.payment, f"bkash {status}")


def close_abandoned(older_than) -> None:
    """After 24h a bKash session can no longer complete; fail what is still open."""
    stale = GatewayTxn.objects.filter(
        status__in=[GatewayTxn.Status.INITIATED, GatewayTxn.Status.UNKNOWN],
        created_at__lt=older_than,
    )
    for txn in stale:
        _close(txn, GatewayTxn.Status.FAILED, {"error": "abandoned"})
