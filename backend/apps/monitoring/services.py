"""MAC matching (PRD §5.2): compare each RADIUS session's MAC to the connection's registered
active MACs, flag mismatches. Never auto-binds an unknown MAC — that would let a clone register
itself. Connections with no registered MAC are not flagged (nothing to compare against)."""

from collections import defaultdict
from collections.abc import Iterable

from django.db import transaction

from apps.connections.models import Connection, ConnectionMac
from apps.core.services import audit
from apps.monitoring.models import RadiusSession
from common.mac import normalize_mac
from integrations.radius.accounting import AccountingSession


def _safe_mac(value: str) -> str:
    try:
        return normalize_mac(value) if value else ""
    except ValueError:
        return ""


@transaction.atomic
def sync_radius_sessions(sessions: Iterable[AccountingSession]) -> dict:
    sessions = list(sessions)
    conns = {
        c.pppoe_username: c
        for c in Connection.objects.filter(pppoe_username__in={s.username for s in sessions})
    }
    registered = defaultdict(set)
    for cm in ConnectionMac.objects.filter(connection__in=conns.values(), is_active=True):
        registered[cm.connection_id].add(cm.mac)
    existing = {
        (r.acct_session_id, r.nas_ip): r
        for r in RadiusSession.objects.filter(
            acct_session_id__in={s.acct_session_id for s in sessions}
        )
    }

    synced = flagged = 0
    for s in sessions:
        conn = conns.get(s.username)
        if conn is None:
            continue
        mac = _safe_mac(s.calling_station_id)
        known = registered[conn.pk]
        mismatch = bool(mac and known and mac not in known)
        prev = existing.get((s.acct_session_id, s.nas_ip))
        RadiusSession.objects.update_or_create(
            acct_session_id=s.acct_session_id,
            nas_ip=s.nas_ip,
            defaults={
                "connection": conn,
                "framed_ip": s.framed_ip,
                "mac": mac,
                "started_at": s.started_at,
                "stopped_at": s.stopped_at,
                "bytes_in": s.bytes_in,
                "bytes_out": s.bytes_out,
                "terminate_cause": s.terminate_cause,
                "mac_mismatch": mismatch,
            },
        )
        synced += 1
        if mac in known:
            ConnectionMac.objects.filter(connection=conn, mac=mac, is_active=True).update(
                last_seen=s.stopped_at or s.started_at
            )
        if mismatch and not (prev and prev.mac_mismatch):
            flagged += 1
            audit(
                None,
                "mac_mismatch",
                "connection",
                conn.public_id,
                {
                    "acct_session_id": s.acct_session_id,
                    "nas_ip": s.nas_ip,
                    "seen_mac": mac,
                    "registered": sorted(known),
                },
            )
    return {"synced": synced, "flagged": flagged}
