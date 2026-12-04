"""Device Gateway jobs (PRD §5): retries with exponential backoff + jitter."""

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.connections.models import Connection
from apps.connections.provisioning import sync_connection
from apps.connections.services import restore_paid, suspend_overdue
from integrations.base import DeviceUnavailable


@shared_task(
    autoretry_for=(DeviceUnavailable,),
    retry_backoff=5,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=6,
    acks_late=True,
)
def sync_connection_task(connection_id: int) -> None:
    sync_connection(connection_id)


@shared_task
def resync_failed_connections() -> int:
    """Safety net: re-queue connections whose sync failed after all retries or never ran."""
    stale = timezone.now() - timedelta(minutes=5)
    ids = list(
        Connection.objects.filter(
            sync_status__in=[Connection.SyncStatus.FAILED, Connection.SyncStatus.PENDING],
            updated_at__lt=stale,
        ).values_list("pk", flat=True)[:500]
    )
    for pk in ids:
        sync_connection_task.delay(pk)
    return len(ids)


@shared_task
def auto_suspend_overdue_task() -> int:
    return suspend_overdue(timezone.localdate())


@shared_task
def auto_restore_paid_task() -> int:
    """Catches restores missed at payment time (e.g. worker was down)."""
    return restore_paid(timezone.localdate())
