"""OLT/ONU polling service (PRD §5.2 P0 "~100 OLT, mixed firmware"). One poll per OLT at a
time (per-device lock), circuit breaker on repeated failures (`integrations.resilience`).
A failed poll marks that OLT's ONUs `unknown` and keeps their last readings (PRD §5.3) —
never a wrong online/offline. Low-signal alerts open below ONU_LOW_RX_DBM and resolve only
1 dB above it (hysteresis, so a signal hovering at the threshold doesn't flap)."""

import logging
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.services import audit
from apps.monitoring import outages
from apps.monitoring.models import Alert, OnuSignalLog
from apps.network.models import Device, OltPort, Onu
from integrations import olt as olt_adapter
from integrations.base import DeviceUnavailable
from integrations.resilience import device_session

log = logging.getLogger(__name__)
HYSTERESIS_DB = Decimal("1")
_FIELDS = [
    "olt_port",
    "onu_index",
    "status",
    "mac",
    "model",
    "rx_power_dbm",
    "tx_power_dbm",
    "last_polled_at",
    "last_logged_at",
    "registered_at",
    "updated_at",
]


def poll_olt(device: Device) -> dict:
    try:
        with device_session(device.pk):
            probe, readings = olt_adapter.poll_device(device)
    except olt_adapter.OltUnsupported as exc:
        _mark_unknown(device, Device.PollingMethod.CLI)
        log.warning("OLT %s unsupported: %s", device.pk, exc)
        return {"ok": False, "error": "unsupported"}
    except DeviceUnavailable as exc:  # includes OltError and an open circuit
        _mark_unknown(device, None)
        log.warning("OLT %s poll failed: %s", device.pk, exc)
        return {"ok": False, "error": str(exc)[:200]}
    return apply_readings(device, readings, probe)


def _mark_unknown(device: Device, method: str | None) -> None:
    Onu.objects.filter(olt_port__device=device).exclude(status=Onu.Status.UNKNOWN).update(
        status=Onu.Status.UNKNOWN, updated_at=timezone.now()
    )
    if method and device.polling_method != method:
        Device.objects.filter(pk=device.pk).update(polling_method=method)


@transaction.atomic
def apply_readings(device: Device, readings, probe=None, now=None) -> dict:
    now = now or timezone.now()
    updates = {"last_seen": now}
    if probe is not None:
        updates["polling_method"] = probe.method
        if not device.firmware and probe.sys_descr:
            updates["firmware"] = probe.sys_descr[:50]
    Device.objects.filter(pk=device.pk).update(**updates)

    ports = {p.port_no: p for p in OltPort.objects.filter(device=device)}
    for r in readings:
        if r.port_no not in ports:
            ports[r.port_no] = OltPort.objects.create(device=device, port_no=r.port_no)
    by_serial = {
        o.serial: o
        for o in Onu.objects.select_for_update().filter(serial__in={r.serial for r in readings})
    }
    seen = set()
    stats = {
        "ok": True,
        "onus": 0,
        "new": 0,
        "alerts_opened": 0,
        "alerts_resolved": 0,
        "incidents_opened": 0,
        "incidents_ended": 0,
    }
    port_polls = {}
    log_every = timedelta(minutes=settings.ONU_SIGNAL_LOG_MINUTES)
    to_log = []
    for r in readings:
        if r.serial in seen:
            continue  # duplicate row from a confused OLT: first one wins
        seen.add(r.serial)
        port = ports[r.port_no]
        onu = by_serial.get(r.serial)
        moved = onu is None or onu.olt_port_id != port.pk or onu.onu_index != r.onu_index
        if moved:
            # whoever the OLT says used to sit in this slot isn't there any more
            Onu.objects.filter(olt_port=port, onu_index=r.onu_index).exclude(
                serial=r.serial
            ).update(olt_port=None, onu_index=None, status=Onu.Status.UNKNOWN, updated_at=now)
        if onu is None:
            onu = Onu(serial=r.serial, registered_at=now)
            stats["new"] += 1
        prev_status = onu.status
        pp = port_polls.setdefault(port.pk, outages.PortPoll())
        pp.was_online += prev_status == Onu.Status.ONLINE
        pp.online_now += r.status == Onu.Status.ONLINE
        if prev_status == Onu.Status.ONLINE and r.status == Onu.Status.OFFLINE:
            pp.dropped.append(onu)
        onu.olt_port, onu.onu_index = port, r.onu_index
        onu.status = r.status
        onu.mac = r.mac or onu.mac
        onu.model = r.model or onu.model
        onu.rx_power_dbm, onu.tx_power_dbm = r.rx_power_dbm, r.tx_power_dbm
        onu.last_polled_at = now
        if (
            prev_status != r.status
            or not onu.last_logged_at
            or onu.last_logged_at <= now - log_every
        ):
            onu.last_logged_at = now
            to_log.append(onu)
        onu.save()  # per-row: ≤512 ONUs per OLT; moves need the slot freed first anyway
        stats["onus"] += 1
        change = _signal_alert(device, onu, now)
        if change:
            stats[f"alerts_{change}"] += 1

    OnuSignalLog.objects.bulk_create(
        OnuSignalLog(
            onu=o,
            sampled_at=now,
            rx_power_dbm=o.rx_power_dbm,
            tx_power_dbm=o.tx_power_dbm,
            status=o.status,
        )
        for o in to_log
    )
    by_pk = {p.pk: p for p in ports.values()}
    for port_pk, pp in port_polls.items():
        change = outages.evaluate(device, by_pk[port_pk], pp, now)
        if change:
            stats[f"incidents_{change}"] += 1
    # registered on this OLT before but missing from a successful read: deregistered/unknown
    Onu.objects.filter(olt_port__device=device).exclude(serial__in=seen).exclude(
        status=Onu.Status.UNKNOWN
    ).update(status=Onu.Status.UNKNOWN, updated_at=now)
    return stats


def _signal_alert(device: Device, onu: Onu, now) -> str:
    threshold = Decimal(str(settings.ONU_LOW_RX_DBM))
    rx = onu.rx_power_dbm
    if onu.status != Onu.Status.ONLINE or rx is None:
        return ""  # offline/no reading: nothing to judge, leave any open alert as is
    if rx < threshold:
        alert, created = Alert.objects.get_or_create(
            onu=onu,
            kind=Alert.Kind.ONU_LOW_SIGNAL,
            resolved_at=None,
            defaults={
                "device": device,
                "severity": Alert.Severity.WARNING,
                "message": f"ONU {onu.serial} সিগন্যাল দুর্বল: {rx} dBm (সীমা {threshold})",
                "opened_at": now,
            },
        )
        if created:
            audit(None, "alert_open", "onu", onu.public_id, {"alert": alert.pk, "rx": rx})
            return "opened"
        return ""
    if rx >= threshold + HYSTERESIS_DB:
        n = Alert.objects.filter(
            onu=onu, kind=Alert.Kind.ONU_LOW_SIGNAL, resolved_at__isnull=True
        ).update(resolved_at=now)
        if n:
            audit(None, "alert_resolve", "onu", onu.public_id, {"rx": rx})
            return "resolved"
    return ""
