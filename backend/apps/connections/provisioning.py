"""Push a connection's desired state to MikroTik/RADIUS. Reconciles from DB, so it's idempotent
and order-independent: whatever the latest status is, that's what the devices get."""

from django.db import transaction
from django.utils import timezone

from apps.connections.models import Connection
from apps.core.models import AuditLog
from integrations.base import DeviceUnavailable, SubscriberState
from integrations.registry import get_provisioners
from integrations.resilience import device_session


def build_state(conn: Connection) -> SubscriberState:
    plan = conn.plan
    return SubscriberState(
        username=conn.pppoe_username,
        password=conn.pppoe_password,
        profile=plan.name,
        rate_limit=f"{plan.upload_kbps}k/{plan.download_kbps}k",
        enabled=conn.status == Connection.Status.ACTIVE,
        static_ip=conn.static_ip,
    )


def _push(conn: Connection) -> None:
    removing = conn.status in (
        Connection.Status.DISCONNECTED,
        Connection.Status.TERMINATED,
        Connection.Status.PENDING,
    )
    for prov in get_provisioners():
        if prov.name == "mikrotik" and not (conn.nas and conn.nas.credential):
            raise DeviceUnavailable("connection has no NAS with API credential")
        if removing:
            prov.remove(conn.nas, conn.pppoe_username)
        else:
            prov.apply(conn.nas, build_state(conn))


def sync_connection(connection_id: int) -> None:
    """Raises DeviceUnavailable on transient failure so the Celery task retries."""
    conn = Connection.objects.select_related(
        "plan", "nas__credential", "nas__radius_credential"
    ).get(pk=connection_id)
    if not conn.pppoe_username:
        return
    try:
        if conn.nas_id:
            with device_session(conn.nas_id):
                _push(conn)
        else:
            _push(conn)
    except DeviceUnavailable as exc:
        _record(conn, Connection.SyncStatus.FAILED, str(exc)[:300])
        raise
    _record(conn, Connection.SyncStatus.SYNCED, "")


def _record(conn: Connection, status: str, error: str) -> None:
    Connection.objects.filter(pk=conn.pk).update(
        sync_status=status,
        sync_error=error,
        synced_at=timezone.now() if status == Connection.SyncStatus.SYNCED else conn.synced_at,
    )
    AuditLog.objects.create(
        action="device_sync",
        entity="connection",
        entity_id=str(conn.public_id),
        result="ok" if not error else "error",
        detail={"status": conn.status, "nas": conn.nas_id, "error": error},
    )


def enqueue_sync(conn: Connection) -> None:
    from apps.connections.tasks import sync_connection_task

    Connection.objects.filter(pk=conn.pk).update(sync_status=Connection.SyncStatus.PENDING)
    transaction.on_commit(lambda: sync_connection_task.delay(conn.pk))
