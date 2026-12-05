from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.connections.models import Connection
from apps.customers.models import Customer
from apps.monitoring.live import record_connection_status
from apps.monitoring.models import ConnectionStatusLog as Log
from apps.monitoring.models import RadiusSession
from apps.monitoring.reports import downtime_report
from apps.plans.models import Plan


def at(*args):
    return timezone.make_aware(datetime(*args), timezone.get_current_timezone())


def make_conns(names, status="active"):
    plan, _ = Plan.objects.get_or_create(name="P", defaults={"upload_kbps": 1, "download_kbps": 1})
    out = {}
    for n in names:
        cust = Customer.objects.create(customer_code=n, name=f"Cust {n}", phone="017")
        out[n] = Connection.objects.create(
            customer=cust, plan=plan, pppoe_username=n, status=status
        )
    return out


def session(conn, sid, started, stopped=None, updated=None):
    RadiusSession.objects.create(
        connection=conn,
        acct_session_id=sid,
        nas_ip="10.0.0.1",
        started_at=started,
        stopped_at=stopped,
        last_update_at=updated,
    )


def statuses(conn):
    return list(conn.status_log.order_by("changed_at", "id").values_list("status", flat=True))


def test_recorder_stores_transitions_only_and_closes_inactive(db):
    now = timezone.now()
    c = make_conns("ABC")
    d = make_conns("D", status="suspended")["D"]
    session(c["A"], "a", now - timedelta(hours=2), updated=now - timedelta(minutes=2))
    stop = now - timedelta(minutes=30)
    session(c["B"], "b", now - timedelta(hours=2), stopped=stop)
    session(d, "d", now - timedelta(hours=2), stopped=stop)

    assert record_connection_status(now)["changed"] == 2  # C has no data, D isn't active
    assert statuses(c["A"]) == ["online"] and statuses(c["C"]) == [] and statuses(d) == []
    assert c["B"].status_log.get().changed_at == stop  # the real stop time, not "now"
    assert record_connection_status(now)["changed"] == 0  # idempotent

    Connection.objects.filter(pk=c["A"].pk).update(status="suspended")
    session(c["B"], "b2", now - timedelta(minutes=5), updated=now - timedelta(minutes=1))
    assert record_connection_status(now + timedelta(minutes=5))["changed"] == 2
    assert statuses(c["A"]) == ["online", "unknown"]  # suspended: no longer measured
    assert statuses(c["B"]) == ["offline", "online"]
    assert record_connection_status(now + timedelta(minutes=10))["changed"] == 0

    sup = APIClient()
    u = get_user_model().objects.create_user(username="s1")
    u.roles.add(Role.objects.get(name="support"))
    sup.force_authenticate(u)
    r = sup.get(f"/api/v1/monitoring/status-history/?connection={c['B'].public_id}")
    assert [row["status"] for row in r.json()["results"]] == ["online", "offline"]
    billing = APIClient()
    b = get_user_model().objects.create_user(username="b1")
    b.roles.add(Role.objects.get(name="billing"))
    billing.force_authenticate(b)
    assert billing.get("/api/v1/monitoring/status-history/").status_code == 403


def test_report_counts_offline_intervals_clipped_to_period(db):
    c = make_conns(["u1", "u2", "u3", "u4"])

    def log(conn, status, when):
        Log.objects.create(connection=c[conn], status=status, changed_at=when)

    log("u1", "offline", at(2025, 2, 28, 23))  # offline when March starts
    log("u1", "online", at(2025, 3, 1, 1))  # 60 min in March
    log("u1", "offline", at(2025, 3, 10, 10))
    log("u1", "unknown", at(2025, 3, 10, 10, 30))  # +30; unknown isn't downtime
    log("u2", "online", at(2025, 3, 31, 20))
    log("u2", "offline", at(2025, 3, 31, 23, 30))  # open until the period ends: 30 min
    log("u3", "online", at(2025, 3, 2))
    log("u4", "offline", at(2025, 4, 2))  # after the period

    rep = downtime_report(date(2025, 3, 1), date(2025, 3, 31))
    got = [(r["pppoe_username"], r["drops"], r["downtime_minutes"]) for r in rep["offline"]]
    assert got == [("u1", 1, 90.0), ("u2", 1, 30.0)]
    assert rep["offline"][0]["availability_pct"] == round(100 * (1 - 90 / (31 * 1440)), 3)
    assert rep["summary"]["offline_connections"] == 2
    assert rep["summary"]["offline_minutes"] == 120.0
