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
