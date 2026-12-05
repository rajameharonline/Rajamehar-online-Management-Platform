from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.connections.models import Connection
from apps.customers.models import Customer
from apps.monitoring.models import RadiusSession
from apps.monitoring.services import sync_radius_sessions
from apps.network.models import Device, OltPort, Onu
from apps.plans.models import Plan
from integrations.radius.accounting import AccountingSession


@pytest.fixture
def world(db):
    now = timezone.now()
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    port = OltPort.objects.create(
        device=Device.objects.create(type="olt", name="O", mgmt_ip="10.5.0.1"), port_no=1
    )
    conns = {}
    for name in "ABCDEF":
        cust = Customer.objects.create(customer_code=name, name=name, phone="017")
        conns[name] = Connection.objects.create(customer=cust, plan=plan, pppoe_username=name)

    def session(conn, sid, started, stopped=None, updated=None):
        RadiusSession.objects.create(
            connection=conn,
            acct_session_id=sid,
            nas_ip="10.0.0.1",
            started_at=started,
            stopped_at=stopped,
            last_update_at=updated,
        )

    def onu(conn, serial, status, idx):
        Onu.objects.create(
            connection=conn, olt_port=port, onu_index=idx, serial=serial, status=status
        )

    session(conns["A"], "a", now - timedelta(hours=5), updated=now - timedelta(minutes=3))
    session(conns["B"], "b", now - timedelta(hours=5), stopped=now - timedelta(hours=1))
    session(conns["C"], "c", now - timedelta(hours=5), updated=now - timedelta(minutes=40))
    onu(conns["C"], "SC", "online", 1)  # stale PPPoE -> fall back to the ONU
    onu(conns["D"], "SD", "offline", 2)  # no RADIUS data at all
    session(conns["F"], "f1", now - timedelta(days=2), updated=now - timedelta(days=1))
    session(conns["F"], "f2", now - timedelta(hours=3), stopped=now - timedelta(hours=2))
    return conns, now


def api(role="support"):
    u, _ = get_user_model().objects.get_or_create(username=f"x-{role}")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_live_status_rules_and_filter(world):
    conns, now = world
    rows = {r["pppoe_username"]: r for r in api().get("/api/v1/connections/").json()["results"]}
    got = {k: (r["online_status"], r["pppoe_status"], r["onu_status"]) for k, r in rows.items()}
    assert got == {
        "A": ("online", "online", ""),
        "B": ("offline", "offline", ""),
        "C": ("online", "unknown", "online"),
        "D": ("offline", "unknown", "offline"),
        "E": ("unknown", "unknown", ""),
        "F": ("offline", "offline", ""),  # newest session wins
    }
    assert rows["B"]["last_online_at"].startswith(str((now - timedelta(hours=1)).date()))
    assert rows["E"]["last_online_at"] is None
    offline = api("noc").get("/api/v1/connections/?online=offline").json()["results"]
    assert sorted(r["pppoe_username"] for r in offline) == ["B", "D", "F"]
    detail = api().get(f"/api/v1/connections/{conns['A'].public_id}/").json()
    assert detail["online_status"] == "online"


def test_sync_stores_interim_update_time(world):
    conns, now = world
    sync_radius_sessions(
        [
            AccountingSession(
                acct_session_id="e1",
                username="E",
                nas_ip="10.0.0.1",
                framed_ip=None,
                calling_station_id="",
                started_at=now - timedelta(hours=1),
                stopped_at=None,
                bytes_in=0,
                bytes_out=0,
                terminate_cause="",
                updated_at=now - timedelta(minutes=2),
            )
        ]
    )
    row = api().get(f"/api/v1/connections/{conns['E'].public_id}/").json()
    assert (row["online_status"], row["pppoe_status"]) == ("online", "online")
