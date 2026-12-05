"""PON mass-outage detection (PRD §5.2 P1): when at least OUTAGE_DROP_RATIO of the ONUs that
were online on one port go offline in the same poll (and there were at least OUTAGE_MIN_ONUS),
open an Incident, record the affected connections, open one master ticket and a critical
`pon_outage` alert (emailed to admin/noc). It ends when at least half of the baseline is back
online. Customers powering off their own ONU one by one never trigger it."""

from dataclasses import dataclass, field

from django.conf import settings

from apps.core.services import audit
from apps.crm.services import create_outage_ticket, resolve_outage_ticket
from apps.monitoring.models import Alert, Incident, IncidentConnection
from apps.notifications.services import notify_alert

RESOLVE_FRACTION = 0.5


@dataclass
class PortPoll:
    was_online: int = 0  # online before this poll (among ONUs read now)
    online_now: int = 0
    dropped: list = field(default_factory=list)  # Onu objects: online -> offline in this poll


def evaluate(device, port, poll: PortPoll, now) -> str:
    """Returns "opened", "ended" or ""."""
    incident = Incident.objects.filter(olt_port=port, ended_at__isnull=True).first()
    if incident is None:
        if (
            poll.was_online >= settings.OUTAGE_MIN_ONUS
            and len(poll.dropped) >= settings.OUTAGE_DROP_RATIO * poll.was_online
        ):
            _open(device, port, poll, now)
            return "opened"
        return ""
    if poll.online_now >= RESOLVE_FRACTION * incident.baseline_online:
        _end(device, incident, poll, now)
        return "ended"
    return ""


def _open(device, port, poll: PortPoll, now) -> None:
    incident = Incident.objects.create(
        device=device,
        olt_port=port,
        started_at=now,
        affected_count=len(poll.dropped),
        baseline_online=poll.was_online,
    )
    conn_ids = {o.connection_id for o in poll.dropped if o.connection_id}
    IncidentConnection.objects.bulk_create(
        IncidentConnection(incident=incident, connection_id=c) for c in sorted(conn_ids)
    )
    where = f"{device.name} PON{port.port_no}"
    create_outage_ticket(
        incident,
        f"স্বয়ংক্রিয়: {where}-এ আউটেজ — {len(poll.dropped)}/{poll.was_online}টি ONU একসাথে অফলাইন, "
        f"প্রভাবিত সংযোগ {len(conn_ids)}টি।",
    )
    alert, created = Alert.objects.get_or_create(
        device=device,
        kind=Alert.Kind.PON_OUTAGE,
        resolved_at=None,
        onu=None,
        defaults={
            "severity": Alert.Severity.CRITICAL,
            "message": f"{where} আউটেজ: {len(poll.dropped)}টি ONU অফলাইন"[:300],
            "opened_at": now,
        },
    )
    audit(None, "incident_open", "device", device.public_id, {"incident": incident.pk})
    if created:
        notify_alert(alert, "opened")


def _end(device, incident: Incident, poll: PortPoll, now) -> None:
    incident.ended_at = now
    incident.save(update_fields=["ended_at"])
    for ticket in incident.tickets.all():
        resolve_outage_ticket(
            ticket, f"স্বয়ংক্রিয়: {poll.online_now}/{incident.baseline_online}টি ONU আবার অনলাইন"
        )
    audit(None, "incident_end", "device", device.public_id, {"incident": incident.pk})
    if Incident.objects.filter(device=device, ended_at__isnull=True).exists():
        return  # another port of this OLT is still out: keep the device alert open
    for alert in Alert.objects.filter(
        device=device, kind=Alert.Kind.PON_OUTAGE, resolved_at__isnull=True
    ):
        alert.resolved_at = now
        alert.save(update_fields=["resolved_at"])
        notify_alert(alert, "resolved")
