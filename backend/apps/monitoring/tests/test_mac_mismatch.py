from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.connections.models import Connection, ConnectionMac
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.monitoring.models import RadiusSession
from apps.monitoring.services import sync_radius_sessions
from apps.monitoring.tasks import sync_radius_sessions_task
from apps.plans.models import Plan, PlanPrice
from integrations.radius.accounting import AccountingSession

NOW = timezone.now()


@pytest.fixture
def conn(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=NOW.date())
    c = Connection.objects.create(customer=cust, plan=plan, pppoe_username="u1", status="active")
    ConnectionMac.objects.create(connection=c, mac="AA-BB-CC-DD-EE-01")
    return c


def sess(sid="s1", user="u1", mac="aa:bb:cc:dd:ee:01", stopped=None):
    return AccountingSession(
        acct_session_id=sid,
        username=user,
        nas_ip="10.0.0.1",
        framed_ip="100.64.0.5",
        calling_station_id=mac,
        started_at=NOW - timedelta(minutes=10),
        stopped_at=stopped,
        bytes_in=100,
        bytes_out=200,
        terminate_cause="",
    )


def test_matching_mac_not_flagged_and_updates_last_seen(conn):
    assert sync_radius_sessions([sess(mac="AABB.CCDD.EE01")]) == {"synced": 1, "flagged": 0}
    s = RadiusSession.objects.get()
    assert not s.mac_mismatch and s.mac == "aa:bb:cc:dd:ee:01"
    assert conn.macs.get().last_seen is not None


def test_mismatch_flagged_once_and_audited(conn):
    assert sync_radius_sessions([sess(mac="11:22:33:44:55:66")])["flagged"] == 1
    # re-sync of the same (still open, then stopped) session: updated, not re-audited
    assert sync_radius_sessions([sess(mac="11:22:33:44:55:66", stopped=NOW)])["flagged"] == 0
    s = RadiusSession.objects.get()
    assert s.mac_mismatch and s.stopped_at is not None
    log = AuditLog.objects.get(action="mac_mismatch")
    assert log.entity_id == str(conn.public_id) and log.detail["seen_mac"] == "11:22:33:44:55:66"
    assert not ConnectionMac.objects.filter(mac="11:22:33:44:55:66").exists()  # never auto-bound


def test_no_registered_mac_unknown_user_or_bad_mac_not_flagged(conn):
    conn.macs.all().delete()
    result = sync_radius_sessions(
        [sess("s1", mac="11:22:33:44:55:66"), sess("s2", user="ghost"), sess("s3", mac="junk")]
    )
    assert result == {"synced": 2, "flagged": 0}
    assert not RadiusSession.objects.filter(mac_mismatch=True).exists()


def test_task_skips_without_radius_provisioner(db):
    assert sync_radius_sessions_task() == 0


def test_sessions_api_filters_and_rbac(conn):
    sync_radius_sessions([sess("s1"), sess("s2", mac="11:22:33:44:55:66")])

    def client(role):
        user = User.objects.create_user(username=f"m-{role}", password="x")
        user.roles.add(Role.objects.get_or_create(name=role)[0])
        c = APIClient()
        c.force_authenticate(user)
        return c

    assert client("billing").get("/api/v1/monitoring/sessions/").status_code == 403
    noc = client("noc")
    assert noc.get("/api/v1/monitoring/sessions/").json()["count"] == 2
    rows = noc.get("/api/v1/monitoring/sessions/?mac_mismatch=true").json()["results"]
    assert [r["acct_session_id"] for r in rows] == ["s2"]
    assert rows[0]["connection"] == str(conn.public_id) and rows[0]["pppoe_username"] == "u1"
    assert noc.post("/api/v1/monitoring/sessions/", {}).status_code == 405
