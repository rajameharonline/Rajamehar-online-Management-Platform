"""Connection live-status history: snapshot `selectors.with_online_status` and store transitions.

Only active connections are measured: a suspended/disconnected connection is offline on purpose,
not a fault, so when a connection leaves `active` its log is closed with `unknown` (not counted as
downtime). Runs after each RADIUS sync and OLT poll cycle; idempotent (no change → no row)."""

from django.db.models import OuterRef, Subquery
from django.utils import timezone

from apps.connections.models import Connection
from apps.monitoring.models import ConnectionStatusLog
from apps.monitoring.selectors import with_online_status

Log = ConnectionStatusLog


def record_connection_status(now=None) -> dict:
    now = now or timezone.now()
    last = Log.objects.filter(connection=OuterRef("pk")).order_by("-changed_at", "-id")
    qs = Connection.objects.annotate(
        _last_status=Subquery(last.values("status")[:1]),
        _last_at=Subquery(last.values("changed_at")[:1]),
    )
    rows = []
    active = with_online_status(qs.filter(status=Connection.Status.ACTIVE)).values_list(
        "pk", "online_status", "last_online_at", "_last_status", "_last_at"
    )
    for pk, status, seen_at, prev, prev_at in active:
        if status == prev or (prev is None and status == Log.Status.UNKNOWN):
            continue
        at = now
        # going offline: the session's stop time is when it really happened (bounded so the log
        # stays ordered and never runs ahead of now)
        if status == Log.Status.OFFLINE and seen_at and seen_at <= now:
            at = max(seen_at, prev_at) if prev_at else seen_at
        rows.append(Log(connection_id=pk, status=status, changed_at=at))
    closed = (
        qs.exclude(status=Connection.Status.ACTIVE)
        .exclude(_last_status__isnull=True)
        .exclude(_last_status=Log.Status.UNKNOWN)
        .values_list("pk", flat=True)
    )
    rows += [Log(connection_id=pk, status=Log.Status.UNKNOWN, changed_at=now) for pk in closed]
    Log.objects.bulk_create(rows, batch_size=1000)
    return {"changed": len(rows)}
