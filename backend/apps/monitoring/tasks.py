from celery import shared_task
from django.conf import settings

from apps.monitoring.services import check_devices, sync_radius_sessions


@shared_task
def sync_radius_sessions_task() -> int:
    """Every 5 min. If the RADIUS DB is down this raises and the next run catches up
    (the read window covers open sessions plus the last hour)."""
    if "radius" not in settings.NETWORK_PROVISIONERS:
        return 0
    from integrations.radius.accounting import recent_sessions

    return sync_radius_sessions(recent_sessions())["synced"]


@shared_task
def check_devices_task() -> dict:
    return check_devices()


@shared_task
def poll_olts_task() -> int:
    """Fan out: one task per active OLT, so ~100 OLTs poll in parallel across the worker pool."""
    from apps.network.models import Device

    ids = list(
        Device.objects.filter(
            type=Device.Type.OLT, is_active=True, deleted_at__isnull=True
        ).values_list("pk", flat=True)
    )
    for pk in ids:
        poll_olt_task.apply_async(args=[pk], expires=settings.OLT_POLL_INTERVAL_SECONDS)
    return len(ids)


@shared_task
def poll_olt_task(device_id: int) -> dict:
    from apps.monitoring.olt import poll_olt
    from apps.network.models import Device

    device = Device.objects.filter(pk=device_id, deleted_at__isnull=True).first()
    return poll_olt(device) if device else {"ok": False, "error": "gone"}


@shared_task
def record_connection_status_task() -> dict:
    """Every 5 min, 2 min after the RADIUS sync, so it sees fresh sessions."""
    from apps.monitoring.live import record_connection_status

    return record_connection_status()
