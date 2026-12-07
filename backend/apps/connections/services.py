"""Connection status changes with append-only history, and overdue auto-suspend/restore."""

from datetime import date, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.billing.models import Invoice
from apps.connections.models import Connection, StatusHistory

AUTO_SUSPEND_REASON = "auto:overdue"
AUTO_RESTORE_REASON = "auto:paid"
OPEN = [Invoice.Status.ISSUED, Invoice.Status.PARTIAL]


@transaction.atomic
def change_status(connection: Connection, to_status: str, reason: str = "", by=None) -> Connection:
    from apps.connections.provisioning import enqueue_sync

    if connection.status == to_status:
        return connection
    StatusHistory.objects.create(
        connection=connection,
        from_status=connection.status,
        to_status=to_status,
        reason=reason,
        changed_by=by,
    )
    connection.status = to_status
    if to_status == Connection.Status.ACTIVE and connection.activated_at is None:
        connection.activated_at = timezone.now()
        if settings.BILLING_CYCLE == "activation":
            from apps.billing.cycles import first_billing_day

            connection.billing_day = first_billing_day(timezone.localdate(connection.activated_at))
    connection.save(update_fields=["status", "activated_at", "billing_day", "updated_at"])
    enqueue_sync(connection)
    return connection


def _overdue_cutoff(today: date) -> date:
    return today - timedelta(days=settings.AUTO_SUSPEND_GRACE_DAYS)


def suspend_overdue(today: date) -> int:
    """Suspend active connections with an unpaid invoice past due date + grace."""
    overdue = Invoice.objects.filter(status__in=OPEN, due_date__lt=_overdue_cutoff(today))
    conns = Connection.objects.filter(
        status=Connection.Status.ACTIVE, pk__in=overdue.values("connection_id")
    )
    count = 0
    for conn in conns:
        change_status(conn, Connection.Status.SUSPENDED, AUTO_SUSPEND_REASON)
        from apps.notifications.customer import suspended

        suspended(conn, conn.history.order_by("-id").values_list("pk", flat=True).first())
        count += 1
    return count


def _was_auto_suspended(conn: Connection) -> bool:
    last = conn.history.order_by("-id").first()
    return bool(
        last
        and last.to_status == Connection.Status.SUSPENDED
        and last.reason == AUTO_SUSPEND_REASON
    )


def restore_paid(today: date, customer=None) -> int:
    """Re-activate auto-suspended connections that no longer have overdue invoices.
    Manually suspended connections are never auto-restored."""
    qs = Connection.objects.filter(status=Connection.Status.SUSPENDED)
    if customer is not None:
        qs = qs.filter(customer=customer)
    overdue_ids = set(
        Invoice.objects.filter(status__in=OPEN, due_date__lt=_overdue_cutoff(today)).values_list(
            "connection_id", flat=True
        )
    )
    count = 0
    for conn in qs:
        if conn.pk not in overdue_ids and _was_auto_suspended(conn):
            change_status(conn, Connection.Status.ACTIVE, AUTO_RESTORE_REASON)
            count += 1
    return count


class TerminateError(Exception):
    pass


@transaction.atomic
def terminate(connection: Connection, reason: str, by=None) -> Connection:
    """Close a disconnected connection for good (PRD §4.1 lifecycle's last step).

    Refused while the connection still has open invoices: collect, or waive through an approved
    adjustment, first. Registered MACs are deactivated and bound ONUs released so the hardware
    can be reused by another customer; history and invoices stay.
    """
    from apps.network.models import Onu

    conn = Connection.objects.select_for_update().get(pk=connection.pk)
    if conn.status != Connection.Status.DISCONNECTED:
        raise TerminateError("only a disconnected connection can be terminated")
    if Invoice.objects.filter(connection=conn, status__in=OPEN).exists():
        raise TerminateError("connection has unpaid invoices")
    conn.macs.filter(is_active=True).update(is_active=False)
    Onu.objects.filter(connection=conn).update(connection=None)
    return change_status(conn, Connection.Status.TERMINATED, reason, by=by)
