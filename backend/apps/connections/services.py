"""Connection status changes with append-only history."""

from django.db import transaction
from django.utils import timezone

from apps.connections.models import Connection, StatusHistory


@transaction.atomic
def change_status(connection: Connection, to_status: str, reason: str = "", by=None) -> Connection:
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
    connection.save(update_fields=["status", "activated_at", "updated_at"])
    return connection
