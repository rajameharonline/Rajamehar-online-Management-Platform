import socket

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.core.models import AuditLog
from apps.monitoring.models import Alert, DeviceHealth, DeviceStatusLog
from apps.monitoring.services import check_devices
from apps.network.models import Device
from integrations.health import ProbeResult, tcp_probe

UP = lambda host, port: ProbeResult(True, latency_ms=5)  # noqa: E731
DOWN = lambda host, port: ProbeResult(False, error="TimeoutError")  # noqa: E731


@pytest.fixture
def device(db):
    return Device.objects.create(type="mikrotik", name="NAS-1", mgmt_ip="10.0.0.1")


def client(role):
    user = User.objects.create_user(username=f"h-{role}", password="x")
    user.roles.add(Role.objects.get_or_create(name=role)[0])
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_down_only_after_consecutive_failures_then_resolves(device):
    assert check_devices(UP)["opened"] == 0
    assert device.health.status == "up"
    device.refresh_from_db()
    assert device.last_seen is not None

    assert check_devices(DOWN)["opened"] == 0  # one failure: still up, no alert
    assert DeviceHealth.objects.get().status == "up"
    assert check_devices(DOWN)["opened"] == 1
    assert check_devices(DOWN)["opened"] == 0  # still down: no duplicate alert
    alert = Alert.objects.get()
    assert alert.resolved_at is None and "NAS-1" in alert.message

    assert check_devices(UP)["resolved"] == 1
    alert.refresh_from_db()
    assert alert.resolved_at is not None
    assert [x.is_up for x in DeviceStatusLog.objects.order_by("id")] == [True, False, True]
    assert AuditLog.objects.filter(action__in=["alert_open", "alert_resolve"]).count() == 2


def test_probe_exception_counts_as_failure_and_inactive_devices_skipped(device):
    Device.objects.create(type="olt", name="OLT-off", mgmt_ip="10.0.0.2", is_active=False)

    def boom(host, port):
        raise RuntimeError("bug")

    assert check_devices(boom)["checked"] == 1
    assert check_devices(boom)["opened"] == 1
    assert DeviceHealth.objects.get().last_error == "probe error: RuntimeError"


def test_tcp_probe_against_local_listener():
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    port = srv.getsockname()[1]
    assert tcp_probe("127.0.0.1", port).is_up
    srv.close()
    assert not tcp_probe("127.0.0.1", port, timeout=0.5).is_up


def test_alerts_api_ack_and_rbac(device):
    check_devices(DOWN)
    check_devices(DOWN)
    support = client("support")
    rows = support.get("/api/v1/monitoring/alerts/?open=true").json()["results"]
    assert len(rows) == 1 and rows[0]["device_name"] == "NAS-1"
    url = f"/api/v1/monitoring/alerts/{rows[0]['id']}/acknowledge/"
    assert support.post(url).status_code == 403
    noc = client("noc")
    r = noc.post(url)
    assert r.status_code == 200 and r.json()["ack_by"] == "h-noc"
    assert noc.post(url).status_code == 409
    assert client("billing").get("/api/v1/monitoring/alerts/").status_code == 403
    dev = noc.get("/api/v1/network/devices/").json()["results"][0]
    assert dev["health_status"] == "down"
