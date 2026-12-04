from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.payments.models import Payment


@shared_task
def expire_stale_pending_payments(hours: int = 24) -> int:
    """Mark pending gateway payments older than `hours` as failed."""
    cutoff = timezone.now() - timedelta(hours=hours)
    return Payment.objects.filter(status=Payment.Status.PENDING, created_at__lt=cutoff).update(
        status=Payment.Status.FAILED
    )
