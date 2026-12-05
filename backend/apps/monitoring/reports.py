"""Downtime / SLA report (PRD §5.2 P1 "ডাউনটাইম নিয়ে SLA রিপোর্ট"). Read-only.

Downtime comes from PON outage incidents (`monitoring.Incident`), each clipped to the period;
an ongoing incident counts until now. A connection's downtime is the time of the incidents it
was recorded in. Ports can't have overlapping incidents (one open per port), so summing per port
is exact. Single-customer faults are not outages and are not counted here — they show up in the
ticket SLA part instead. Computed in Python: incidents per month are few.

`offline` is the other view: per-connection offline time from `ConnectionStatusLog` (live-status
transitions), whatever the cause — a single customer's fault as well as a PON outage. `unknown`
time (no data, or connection not active) is not counted as down."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta

from django.db.models import OuterRef, Q, Subquery
from django.utils import timezone

from apps.connections.models import Connection
from apps.crm.models import Ticket
from apps.monitoring.models import ConnectionStatusLog, Incident, IncidentConnection

MAX_DAYS = 366
TOP_CONNECTIONS = 50


def period_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    """[start 00:00, end+1 00:00) in the project time zone; `end` is inclusive."""
    tz = timezone.get_current_timezone()
    return (
        timezone.make_aware(datetime.combine(start, time.min), tz),
        timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), tz),
    )


def _minutes(td: timedelta) -> float:
    return round(td.total_seconds() / 60, 1)


def _availability(down: timedelta, period: timedelta) -> float:
    return round(max(0.0, 100 * (1 - down / period)), 3) if period else 100.0


def downtime_report(start: date, end: date) -> dict:
    lo, hi = period_bounds(start, end)
    now = timezone.now()
    hi_eff = min(hi, max(now, lo))  # nothing after "now" can be down yet
    period = hi_eff - lo
    incidents = list(
        Incident.objects.filter(started_at__lt=hi_eff)
        .filter(Q(ended_at__isnull=True) | Q(ended_at__gt=lo))
        .select_related("device", "olt_port")
        .order_by("started_at")
    )
    dur = {
        i.pk: max(timedelta(0), min(i.ended_at or now, hi_eff) - max(i.started_at, lo))
        for i in incidents
    }

    ports = {}
    for i in incidents:
        row = ports.setdefault(
            i.olt_port_id,
            {
                "device": str(i.device.public_id),
                "device_name": i.device.name,
                "port_no": i.olt_port.port_no,
                "incidents": 0,
                "_down": timedelta(0),
                "affected_onus": 0,
            },
        )
        row["incidents"] += 1
        row["_down"] += dur[i.pk]
        row["affected_onus"] += i.affected_count

    conn_down = defaultdict(lambda: {"incidents": 0, "_down": timedelta(0)})
    links = IncidentConnection.objects.filter(incident__in=incidents).select_related(
        "connection__customer"
    )
    conn_info = {}
    for link in links:
        c = conn_down[link.connection_id]
        c["incidents"] += 1
        c["_down"] += dur[link.incident_id]
        conn_info[link.connection_id] = link.connection

    def finish(row):
        down = row.pop("_down")
        row["downtime_minutes"] = _minutes(down)
        row["availability_pct"] = _availability(down, period)
        return row

    port_rows = sorted((finish(r) for r in ports.values()), key=lambda r: -r["downtime_minutes"])
    conn_rows = []
    for cid, row in conn_down.items():
        conn = conn_info[cid]
        conn_rows.append(
            finish(
                {
                    "connection": str(conn.public_id),
                    "pppoe_username": conn.pppoe_username,
                    "customer_name": conn.customer.name,
                    **row,
                }
            )
        )
    conn_rows.sort(key=lambda r: (-r["downtime_minutes"], r["pppoe_username"] or ""))
    customer_minutes = sum(r["downtime_minutes"] for r in conn_rows)
    offline_rows = _connection_offline(lo, hi_eff, now, period)

    return {
        "from": start,
        "to": end,
        "period_minutes": _minutes(period),
        "summary": {
            "incidents": len(incidents),
            "ongoing": sum(1 for i in incidents if i.ended_at is None),
            "outage_minutes": _minutes(sum(dur.values(), timedelta(0))),
            "affected_connections": len(conn_rows),
            "connection_downtime_minutes": round(customer_minutes, 1),
            "offline_connections": len(offline_rows),
            "offline_minutes": round(sum(r["downtime_minutes"] for r in offline_rows), 1),
        },
        "ports": port_rows,
        "connections": conn_rows[:TOP_CONNECTIONS],
        "offline": offline_rows[:TOP_CONNECTIONS],
        "tickets": _ticket_sla(lo, hi, now),
    }


def _connection_offline(lo, hi, now, period) -> list[dict]:
    """Offline intervals per connection, clipped to [lo, hi). The state at `lo` comes from each
    connection's last transition before it; an interval still open runs until `hi`."""
    Log = ConnectionStatusLog
    before = Connection.objects.annotate(
        _prev=Subquery(
            Log.objects.filter(connection=OuterRef("pk"), changed_at__lt=lo)
            .order_by("-changed_at", "-id")
            .values("id")[:1]
        )
    ).filter(_prev__isnull=False)
    logs = (
        Log.objects.filter(
            Q(pk__in=before.values("_prev")) | Q(changed_at__gte=lo, changed_at__lt=hi)
        )
        .order_by("connection_id", "changed_at", "id")
        .values_list("connection_id", "status", "changed_at")
    )
    per_conn = defaultdict(list)
    for cid, status, at in logs:
        per_conn[cid].append((status, at))
    stats = {}
    for cid, events in per_conn.items():
        down, drops = timedelta(0), 0
        for n, (status, at) in enumerate(events):
            if status != Log.Status.OFFLINE:
                continue
            end = events[n + 1][1] if n + 1 < len(events) else hi
            down += max(timedelta(0), min(end, hi) - max(at, lo))
            drops += at >= lo
        if down:
            stats[cid] = (down, drops)
    conns = Connection.objects.filter(pk__in=stats).select_related("customer")
    rows = [
        {
            "connection": str(c.public_id),
            "pppoe_username": c.pppoe_username,
            "customer_name": c.customer.name,
            "drops": stats[c.pk][1],
            "downtime_minutes": _minutes(stats[c.pk][0]),
            "availability_pct": _availability(stats[c.pk][0], period),
        }
        for c in conns
    ]
    rows.sort(key=lambda r: (-r["downtime_minutes"], r["pppoe_username"] or ""))
    return rows


def _ticket_sla(lo, hi, now) -> dict:
    """Tickets opened in the period: met = closed by its SLA deadline; breached = closed late,
    or still open past it; pending = still open, deadline not reached; no_sla = no policy."""
    out = {"total": 0, "met": 0, "breached": 0, "pending": 0, "no_sla": 0}
    rows = Ticket.objects.filter(opened_at__gte=lo, opened_at__lt=hi).values_list(
        "sla_due_at", "closed_at"
    )
    for due, closed in rows:
        out["total"] += 1
        if due is None:
            out["no_sla"] += 1
        elif closed is not None:
            out["met" if closed <= due else "breached"] += 1
        else:
            out["breached" if now > due else "pending"] += 1
    judged = out["met"] + out["breached"]
    out["met_pct"] = round(100 * out["met"] / judged, 1) if judged else None
    return out
