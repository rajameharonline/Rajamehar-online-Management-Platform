"""Read FreeRADIUS accounting (standard `radacct` table) on the `radius` DB alias. Raw SQL only."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import connections
from django.utils import timezone

DB = "radius"


@dataclass(frozen=True)
class AccountingSession:
    acct_session_id: str
    username: str
    nas_ip: str
    framed_ip: str | None
    calling_station_id: str  # PPPoE client MAC as reported by the NAS
    started_at: datetime | None
    stopped_at: datetime | None
    bytes_in: int
    bytes_out: int
    terminate_cause: str
    updated_at: datetime | None = None  # last Interim-Update (acctupdatetime)


def recent_sessions(window: timedelta = timedelta(hours=1), limit: int = 5000):
    """Open sessions plus any that started/stopped within `window`. Re-reading the same session
    is expected: the caller upserts by (acct_session_id, nas_ip)."""
    since = timezone.now() - window
    with connections[DB].cursor() as cur:
        cur.execute(
            "SELECT acctsessionid, username, host(nasipaddress), host(framedipaddress), "
            "callingstationid, acctstarttime, acctstoptime, COALESCE(acctinputoctets, 0), "
            "COALESCE(acctoutputoctets, 0), acctterminatecause, acctupdatetime FROM radacct "
            "WHERE acctstoptime IS NULL OR acctstarttime >= %s OR acctstoptime >= %s "
            "ORDER BY radacctid DESC LIMIT %s",
            [since, since, limit],
        )
        rows = cur.fetchall()
    return [
        AccountingSession(
            acct_session_id=r[0],
            username=r[1],
            nas_ip=r[2],
            framed_ip=r[3],
            calling_station_id=r[4] or "",
            started_at=r[5],
            stopped_at=r[6],
            bytes_in=int(r[7]),
            bytes_out=int(r[8]),
            terminate_cause=r[9] or "",
            updated_at=r[10],
        )
        for r in rows
    ]
