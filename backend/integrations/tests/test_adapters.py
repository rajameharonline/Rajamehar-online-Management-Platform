import json
from unittest import mock

import pytest
from django.core.cache import cache
from django.db import connection

from integrations import resilience
from integrations.base import DeviceUnavailable, SubscriberState
from integrations.mikrotik import MikrotikProvisioner
from integrations.radius import provisioner as radius_mod

STATE = SubscriberState("u1", "pw", "20M", "10000k/20000k", enabled=False, static_ip="10.0.0.5")


def device(dev_id=1):
    d = mock.Mock(
        id=dev_id,
        mgmt_ip="192.0.2.1",
        api_port=8729,
        credential=mock.Mock(vault_key="nas1"),
        radius_credential=None,
    )
    d.name = "nas1"
    return d


class FakePath:
    def __init__(self, rows):
        self.rows, self.added, self.updated, self.removed = rows, [], [], []

    def select(self, *_):
        return self

    def where(self, *_):
        return list(self.rows)

    def add(self, **kw):
        self.added.append(kw)

    def update(self, **kw):
        self.updated.append(kw)

    def remove(self, *ids):
        self.removed.extend(ids)


@pytest.fixture
def creds(monkeypatch):
    monkeypatch.setenv("VAULT_NAS1", json.dumps({"username": "api", "password": "x"}))


def test_mikrotik_updates_existing_secret_and_kicks_session(creds, settings):
    secrets, active = FakePath([{".id": "*1"}]), FakePath([{".id": "*A"}])
    api = mock.Mock()
    api.path.side_effect = lambda *p: secrets if p == ("ppp", "secret") else active
    with mock.patch("integrations.mikrotik.connect", return_value=api):
        MikrotikProvisioner().apply(device(), STATE)
    upd = secrets.updated[0]
    assert upd[".id"] == "*1" and upd["disabled"] == "yes" and upd["remote-address"] == "10.0.0.5"
    assert active.removed == ["*A"] and api.close.called


def test_mikrotik_adds_missing_secret_without_kick_when_enabled(creds):
    secrets, active = FakePath([]), FakePath([{".id": "*A"}])
    api = mock.Mock()
    api.path.side_effect = lambda *p: secrets if p == ("ppp", "secret") else active
    enabled = SubscriberState("u1", "pw", "20M", "1k/2k", enabled=True)
    with mock.patch("integrations.mikrotik.connect", return_value=api):
        MikrotikProvisioner().apply(device(), enabled)
    assert secrets.added[0]["disabled"] == "no" and active.removed == []


def test_mikrotik_timeout_is_transient(creds):
    with mock.patch("integrations.mikrotik.connect", side_effect=TimeoutError()):
        with pytest.raises(DeviceUnavailable):
            MikrotikProvisioner().apply(device(), STATE)


def test_circuit_breaker_opens_after_failures():
    cache.clear()
    for _ in range(resilience.FAILURE_THRESHOLD):
        with pytest.raises(DeviceUnavailable):
            with resilience.device_session(7):
                raise DeviceUnavailable("timeout")
    with pytest.raises(DeviceUnavailable, match="circuit open"):
        with resilience.device_session(7):
            pass


def test_device_lock_allows_one_session():
    cache.clear()
    with resilience.device_session(8):
        with pytest.raises(DeviceUnavailable, match="busy"):
            with resilience.device_session(8):
                pass


@pytest.mark.django_db
def test_radius_writes_sql_schema(monkeypatch):
    monkeypatch.setattr(radius_mod, "DB", "default")
    with connection.cursor() as cur:
        cur.execute("CREATE TABLE radcheck (username text, attribute text, op text, value text)")
        cur.execute("CREATE TABLE radreply (username text, attribute text, op text, value text)")
        cur.execute("CREATE TABLE radusergroup (username text, groupname text, priority int)")
    prov = radius_mod.RadiusProvisioner()
    prov.apply(None, SubscriberState("u1", "pw", "20M", "1k/2k", enabled=True))
    prov.apply(None, STATE)  # idempotent re-apply, now suspended
    with connection.cursor() as cur:
        cur.execute("SELECT groupname FROM radusergroup WHERE username='u1'")
        assert cur.fetchall() == [("suspended",)]
        cur.execute("SELECT COUNT(*) FROM radcheck WHERE username='u1'")
        assert cur.fetchone()[0] == 1
        cur.execute("SELECT value FROM radreply WHERE attribute='Framed-IP-Address'")
        assert cur.fetchone()[0] == "10.0.0.5"
    prov.remove(None, "u1")
    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM radreply")
        assert cur.fetchone()[0] == 0
