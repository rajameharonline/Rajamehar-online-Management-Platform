"""MAC matching (PRD §5.2): compare each RADIUS session's MAC to the connection's registered
active MACs, flag mismatches. Never auto-binds an unknown MAC — that would let a clone register
itself. Connections with no registered MAC are not flagged (nothing to compare against)."""

from collections import defaultdict
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.module_loading import import_string

from apps.connections.models import Connection, ConnectionMac
from apps.core.services import audit
from apps.monitoring.models import Alert, DeviceHealth, DeviceStatusLog, RadiusSession, UsageDaily
from apps.network.models import Device
from apps.notifications.services import notify_alert
from common.mac import normalize_mac
from integrations.health import ProbeResult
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
    usage = defaultdict(lambda: [0, 0])  # (connection_id, day) -> [in, out]
    for s in sessions:
        conn = conns.get(s.username)
        if conn is None:
            continue
        mac = _safe_mac(s.calling_station_id)
        known = registered[conn.pk]
        mismatch = bool(mac and known and mac not in known)
        prev = existing.get((s.acct_session_id, s.nas_ip))
        day = timezone.localdate(s.stopped_at or s.updated_at or timezone.now())
        for i, (new, old) in enumerate(
            (
                (s.bytes_in, prev.bytes_in if prev else 0),
                (s.bytes_out, prev.bytes_out if prev else 0),
            )
        ):
            # counters only grow within a session; a smaller value means the NAS restarted the
            # counter, so the new value itself is the traffic since then
            usage[(conn.pk, day)][i] += new - old if new >= old else new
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
                "last_update_at": s.updated_at,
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
    _add_usage(usage)
    return {"synced": synced, "flagged": flagged}


@transaction.atomic
def _add_usage(usage: dict) -> None:
    for (conn_id, day), (b_in, b_out) in usage.items():
        if not (b_in or b_out):
            continue
        row, created = UsageDaily.objects.select_for_update().get_or_create(
            connection_id=conn_id, day=day, defaults={"bytes_in": b_in, "bytes_out": b_out}
        )
        if not created:
            UsageDaily.objects.filter(pk=row.pk).update(
                bytes_in=F("bytes_in") + b_in, bytes_out=F("bytes_out") + b_out
            )


# --- Device health (PRD §5.2: poll every 30 s, alert within 2 min) ---------------------------


def _safe_probe(probe, device) -> ProbeResult:
    try:
        return probe(device.mgmt_ip, device.api_port)
    except Exception as exc:  # a broken probe must not stop the other devices' checks
        return ProbeResult(False, error=f"probe error: {type(exc).__name__}"[:200])


def check_devices(probe=None) -> dict:
    """Probe every active device in parallel (a slow/dead device costs one timeout, not the
    whole run), then record results. A device is marked down only after
    DEVICE_DOWN_AFTER_FAILURES consecutive failures, so one dropped probe doesn't page anyone."""
    probe = probe or import_string(settings.DEVICE_HEALTH_PROBE)
    devices = list(Device.objects.filter(is_active=True, deleted_at__isnull=True))
    if not devices:
        return {"checked": 0, "opened": 0, "resolved": 0}
    with ThreadPoolExecutor(max_workers=min(32, len(devices))) as pool:
        results = list(pool.map(lambda d: _safe_probe(probe, d), devices))
    now = timezone.now()
    opened = resolved = 0
    for device, result in zip(devices, results, strict=True):
        change = _record_probe(device, result, now)
        opened += change == "opened"
        resolved += change == "resolved"
    return {"checked": len(devices), "opened": opened, "resolved": resolved}


@transaction.atomic
def _record_probe(device: Device, result: ProbeResult, now) -> str:
    health, _ = DeviceHealth.objects.select_for_update().get_or_create(device=device)
    prev = health.status
    health.consecutive_failures = 0 if result.is_up else health.consecutive_failures + 1
    if result.is_up:
        new = DeviceHealth.Status.UP
    elif health.consecutive_failures >= settings.DEVICE_DOWN_AFTER_FAILURES:
        new = DeviceHealth.Status.DOWN
    else:
        new = prev  # single failure: keep the last known status
    health.status = new
    health.latency_ms = result.latency_ms
    health.last_error = result.error
    health.last_checked_at = now
    health.save()
    if result.is_up:
        Device.objects.filter(pk=device.pk).update(last_seen=now)
    if new == prev or new == DeviceHealth.Status.UNKNOWN:
        return ""
    DeviceStatusLog.objects.create(
        device=device,
        checked_at=now,
        is_up=new == DeviceHealth.Status.UP,
        latency_ms=result.latency_ms,
        error=result.error,
    )
    if new == DeviceHealth.Status.DOWN:
        alert, created = Alert.objects.get_or_create(
            device=device,
            kind=Alert.Kind.DEVICE_DOWN,
            resolved_at=None,
            defaults={
                "severity": Alert.Severity.CRITICAL,
                "message": f"{device.name} ({device.mgmt_ip}) সাড়া দিচ্ছে না: {result.error}"[
                    :300
                ],
                "opened_at": now,
            },
        )
        if created:
            audit(None, "alert_open", "device", device.public_id, {"alert": alert.pk})
            notify_alert(alert, "opened")
            return "opened"
        return ""
    if prev == DeviceHealth.Status.DOWN:
        open_alerts = list(
            Alert.objects.filter(
                device=device, kind=Alert.Kind.DEVICE_DOWN, resolved_at__isnull=True
            )
        )
        for alert in open_alerts:
            alert.resolved_at = now
            alert.save(update_fields=["resolved_at"])
            notify_alert(alert, "resolved")
        if open_alerts:
            audit(None, "alert_resolve", "device", device.public_id, {})
            return "resolved"
    return ""


@transaction.atomic
def acknowledge_alert(alert: Alert, user) -> Alert:
    alert = Alert.objects.select_for_update().get(pk=alert.pk)
    if alert.ack_at:
        raise ValueError("Alert already acknowledged")
    alert.ack_by = user
    alert.ack_at = timezone.now()
    alert.save(update_fields=["ack_by", "ack_at"])
    return alert
