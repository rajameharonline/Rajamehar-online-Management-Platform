from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.monitoring.models import Alert, OnuSignalLog
from apps.monitoring.olt import apply_readings, poll_olt
from apps.network.models import CredentialRef, Device, Onu
from apps.plans.models import Plan
from integrations.olt import OnuReading, parse_power
from integrations.olt.base import OltError
from integrations.olt.profiles import DEFAULT_PROFILES, SYS_DESCR, SYS_OBJECT_ID

COLS = DEFAULT_PROFILES[0]["columns"]


class FakeSnmp:
    """Stands in for integrations.olt.snmp.SnmpClient: DATA = {oid: value or {suffix: value}}."""

    DATA: dict = {}
    FAIL = False
    seen_community = None

    def __init__(self, host, credential, port=161):
        FakeSnmp.seen_community = credential.get("community")

    def get(self, oid):
        if self.FAIL:
            raise OltError("timeout")
        return self.DATA.get(oid)

    def walk(self, oid):
        if self.FAIL:
            raise OltError("timeout")
        return dict(self.DATA.get(oid, {}))


def agent(rows):
    """rows: {(port, idx): (serial, status, rx_raw, mac_raw)} -> FakeSnmp.DATA"""
    data = {SYS_OBJECT_ID: "1.3.6.1.4.1.37950.1.1", SYS_DESCR: "V1600D8 V2.1.6R"}
    for col in ("serial", "status", "rx", "mac"):
        data[COLS[col]] = {}
    for (port, idx), (serial, status, rx, mac) in rows.items():
        sfx = f"{port}.{idx}"
        data[COLS["serial"]][sfx] = serial
        data[COLS["status"]][sfx] = status
        data[COLS["rx"]][sfx] = rx
        data[COLS["mac"]][sfx] = mac
    FakeSnmp.DATA = data
    FakeSnmp.FAIL = False


@pytest.fixture
def olt(db, settings, monkeypatch):
    cache.clear()
    settings.OLT_SNMP_CLIENT = "apps.monitoring.tests.test_olt.FakeSnmp"
    monkeypatch.setenv("VAULT_OLT_SNMP", '{"community": "s3cret"}')
    cred = CredentialRef.objects.create(vault_key="olt_snmp", kind="snmp")
    return Device.objects.create(type="olt", name="OLT-1", mgmt_ip="10.1.0.1", credential=cred)


def staff(role):
    u = User.objects.create_user(username=f"o-{role}", password="x")
    u.roles.add(Role.objects.get_or_create(name=role)[0])
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_parse_power_units_and_sentinels():
    assert parse_power("-2350", "0.01") == Decimal("-23.50")
    assert parse_power("-21.3 dBm", "0.01") == Decimal("-21.30")
    assert parse_power("-65535", "1") is None  # "no reading" sentinel
    assert parse_power("", "0.01") is None and parse_power("n/a", "0.01") is None


def test_poll_creates_ports_onus_logs_and_low_signal_alert(olt):
    agent(
        {
            (1, 1): ("VSOL0000AAAA", "1", "-2350", "0x001122334455"),
            (1, 2): ("vsol0000bbbb", "1", "-28.10", "00-11-22-33-44-66"),
            (2, 1): ("VSOL0000CCCC", "2", "-65535", ""),
        }
    )
    stats = poll_olt(olt)
    assert stats["ok"] and stats["onus"] == 3 and stats["new"] == 3
    assert FakeSnmp.seen_community == "s3cret"
    olt.refresh_from_db()
    assert olt.polling_method == "snmp" and olt.firmware.startswith("V1600D8")
    assert olt.olt_ports.count() == 2
    a = Onu.objects.get(serial="VSOL0000AAAA")
    assert (a.status, a.rx_power_dbm, a.mac) == ("online", Decimal("-23.50"), "00:11:22:33:44:55")
    assert Onu.objects.get(serial="VSOL0000BBBB").mac == "00:11:22:33:44:66"  # serial upper-cased
    c = Onu.objects.get(serial="VSOL0000CCCC")
    assert c.status == "offline" and c.rx_power_dbm is None
    assert OnuSignalLog.objects.count() == 3
    alert = Alert.objects.get(kind="onu_low_signal")
    assert (
        alert.onu.serial == "VSOL0000BBBB" and alert.device == olt and alert.severity == "warning"
    )
    assert AuditLog.objects.filter(action="alert_open", entity="onu").count() == 1


def test_alert_hysteresis_and_log_throttling(olt):
    agent({(1, 1): ("S1", "1", "-28.00", "")})
    poll_olt(olt)
    agent({(1, 1): ("S1", "1", "-26.50", "")})  # above -27 but inside the 1 dB band
    poll_olt(olt)
    assert Alert.objects.filter(resolved_at__isnull=True).count() == 1
    assert OnuSignalLog.objects.count() == 1  # same status within the hour: no extra sample
    agent({(1, 1): ("S1", "1", "-25.90", "")})
    assert poll_olt(olt)["alerts_resolved"] == 1
    agent({(1, 1): ("S1", "2", "", "")})  # status change is always logged
    poll_olt(olt)
    assert OnuSignalLog.objects.count() == 2
    Onu.objects.update(last_logged_at=timezone.now() - timedelta(hours=2))
    poll_olt(olt)
    assert OnuSignalLog.objects.count() == 3


def test_failed_or_unsupported_poll_marks_unknown_but_keeps_readings(olt):
    agent({(1, 1): ("S1", "1", "-20.00", "")})
    poll_olt(olt)
    FakeSnmp.FAIL = True
    assert poll_olt(olt)["ok"] is False
    onu = Onu.objects.get()
    assert onu.status == "unknown" and onu.rx_power_dbm == Decimal("-20.00")

    agent({(1, 1): ("S1", "1", "-20.00", "")})
    FakeSnmp.DATA[SYS_OBJECT_ID] = "1.3.6.1.4.1.9999.1"  # some other vendor/firmware
    poll_olt(olt)  # unsupported: never reads the ONU table
    olt.refresh_from_db()
    assert olt.polling_method == "cli" and Onu.objects.get().status == "unknown"


def test_missing_credential_is_a_failed_poll(olt, monkeypatch):
    monkeypatch.delenv("VAULT_OLT_SNMP")
    res = poll_olt(olt)
    assert res["ok"] is False and "s3cret" not in res["error"]


def test_onu_moves_and_disappears_without_unique_conflicts(olt):
    agent({(1, 1): ("A", "1", "", ""), (1, 2): ("B", "1", "", ""), (1, 3): ("C", "1", "", "")})
    poll_olt(olt)
    agent({(1, 1): ("B", "1", "", ""), (1, 2): ("A", "1", "", "")})  # swapped, C gone
    assert poll_olt(olt)["ok"]
    got = {o.serial: (o.onu_index, o.status) for o in Onu.objects.all()}
    assert got == {"A": (2, "online"), "B": (1, "online"), "C": (3, "unknown")}


def test_onu_api_filters_ports_binding_and_poll_action(olt, django_capture_on_commit_callbacks):
    apply_readings(
        olt,
        [
            OnuReading(1, 1, "LOW1", "online", rx_power_dbm=Decimal("-29")),
            OnuReading(1, 2, "OK1", "online", rx_power_dbm=Decimal("-20")),
            OnuReading(2, 1, "OFF1", "offline"),
        ],
    )
    noc = staff("noc")
    low = noc.get("/api/v1/network/onus/?signal=low").json()["results"]
    assert [o["serial"] for o in low] == ["LOW1"] and low[0]["signal"] == "low"
    assert low[0]["device_name"] == "OLT-1" and low[0]["port_no"] == 1
    ports = noc.get(f"/api/v1/network/olt-ports/?device={olt.public_id}").json()
    assert [(p["port_no"], p["online"], p["total"]) for p in ports] == [(1, 2, 2), (2, 0, 1)]

    customer = Customer.objects.create(customer_code="C1", name="X", phone="017")
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    conn = Connection.objects.create(customer=customer, plan=plan, pppoe_username="u1")
    onu = Onu.objects.get(serial="OK1")
    sup = staff("support")
    assert sup.get("/api/v1/connections/?search=u1").json()["count"] == 1  # binding picker
    r = sup.patch(
        f"/api/v1/network/onus/{onu.public_id}/",
        {"connection": str(conn.public_id), "serial": "HACKED", "status": "online"},
        format="json",
    )
    assert r.status_code == 200 and r.json()["connection_username"] == "u1"
    onu.refresh_from_db()
    assert onu.connection == conn and onu.serial == "OK1"  # poller fields stay read-only
    assert AuditLog.objects.filter(entity="onu", action="update").exists()
    assert staff("billing").get("/api/v1/network/onus/").status_code == 403
    assert sup.get(f"/api/v1/network/onus/{onu.public_id}/signal/").status_code == 200

    with django_capture_on_commit_callbacks(execute=True):
        assert noc.post(f"/api/v1/network/devices/{olt.public_id}/poll/").status_code == 202
    nas = Device.objects.create(type="mikrotik", name="NAS", mgmt_ip="10.1.0.2")
    assert noc.post(f"/api/v1/network/devices/{nas.public_id}/poll/").status_code == 409
    assert sup.post(f"/api/v1/network/devices/{olt.public_id}/poll/").status_code == 403
