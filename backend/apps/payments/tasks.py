from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.payments.models import Payment


@shared_task
def expire_stale_pending_payments(hours: int = 24) -> int:
    """Mark pending gateway payments older than `hours` as failed."""
    cutoff = timezone.now() - timedelta(hours=hours)
    # bKash payments are resolved by verify_pending_bkash (query first, never blind-fail)
    return (
        Payment.objects.filter(status=Payment.Status.PENDING, created_at__lt=cutoff)
        .exclude(method=Payment.Method.BKASH)
        .update(status=Payment.Status.FAILED)
    )


@shared_task
def verify_pending_bkash() -> int:
    """Resolve bKash checkouts whose outcome is unknown or abandoned, via Query API."""
    from apps.payments.bkash import close_abandoned, resolve
    from apps.payments.models import GatewayTxn

    now = timezone.now()
    txns = GatewayTxn.objects.filter(bkash_payment_id__isnull=False).filter(
        status=GatewayTxn.Status.UNKNOWN
    ) | GatewayTxn.objects.filter(
        bkash_payment_id__isnull=False,
        status=GatewayTxn.Status.INITIATED,
        created_at__lt=now - timedelta(minutes=15),
    )
    count = 0
    for txn in txns.select_related("payment")[:200]:
        resolve(txn)
        count += 1
    close_abandoned(now - timedelta(hours=24))
    return count
