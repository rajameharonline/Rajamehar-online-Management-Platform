"""Downtime / SLA report (PRD §5.2 P1 "ডাউনটাইম নিয়ে SLA রিপোর্ট"). Read-only.

Downtime comes from PON outage incidents (`monitoring.Incident`), each clipped to the period;
an ongoing incident counts until now. A connection's downtime is the time of the incidents it
was recorded in. Ports can't have overlapping incidents (one open per port), so summing per port
is exact. Single-customer faults are not outages and are not counted here — they show up in the
ticket SLA part instead. Computed in Python: incidents per month are few."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone

from apps.crm.models import Ticket
from apps.monitoring.models import Incident, IncidentConnection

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
        },
        "ports": port_rows,
        "connections": conn_rows[:TOP_CONNECTIONS],
        "tickets": _ticket_sla(lo, hi, now),
    }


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
