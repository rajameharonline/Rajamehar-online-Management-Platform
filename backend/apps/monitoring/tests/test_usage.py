from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.connections.models import Connection
from apps.customers.models import Customer
from apps.monitoring.models import UsageDaily
from apps.monitoring.services import sync_radius_sessions
from apps.plans.models import Plan
from integrations.radius.accounting import AccountingSession

GB = 1024**3


def sess(sid, user, b_in, b_out, updated, stopped=None):
    return AccountingSession(
        acct_session_id=sid,
        username=user,
        nas_ip="10.0.0.1",
        framed_ip=None,
        calling_station_id="",
        started_at=updated - timedelta(hours=1),
        stopped_at=stopped,
        bytes_in=b_in,
        bytes_out=b_out,
        terminate_cause="",
        updated_at=updated,
    )


def test_usage_accumulates_counter_growth_per_day_and_reports(db):
    plan = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1)
    conns = {}
    for n in ("rahim", "karim"):
        cust = Customer.objects.create(customer_code=n, name=n.title(), phone="017")
        conns[n] = Connection.objects.create(customer=cust, plan=plan, pppoe_username=n)
    tz = timezone.get_current_timezone()
    today = timezone.localdate()
    y = timezone.make_aware(datetime.combine(today - timedelta(days=1), datetime.min.time()), tz)
    t = timezone.make_aware(datetime.combine(today, datetime.min.time()), tz) + timedelta(hours=1)

    sync_radius_sessions([sess("a", "rahim", 1 * GB, 4 * GB, y + timedelta(hours=20))])
    sync_radius_sessions([sess("a", "rahim", 1 * GB, 4 * GB, y + timedelta(hours=21))])  # no growth
    sync_radius_sessions([sess("a", "rahim", 2 * GB, 10 * GB, t)])  # same session, next day
    sync_radius_sessions([sess("a", "rahim", 1 * GB, 1 * GB, t + timedelta(minutes=5))])  # reset
    sync_radius_sessions([sess("k", "karim", 0, 3 * GB, t), sess("x", "nobody", 9, 9, t)])

    u = {
        r.day: (r.bytes_in, r.bytes_out)
        for r in UsageDaily.objects.filter(connection=conns["rahim"])
    }
    assert u == {today - timedelta(days=1): (GB, 4 * GB), today: (2 * GB, 7 * GB)}

    c = APIClient()
    user = get_user_model().objects.create_user(username="noc1")
    user.roles.add(Role.objects.get(name="noc"))
    c.force_authenticate(user)
    month = today.strftime("%Y-%m")
    r = c.get(f"/api/v1/monitoring/usage/{conns['rahim'].public_id}/?month={month}").json()
    assert len(r["daily"]) == today.day and r["daily"][-1]["bytes_out"] == 7 * GB
    if today.day > 1:  # yesterday is in the same month
        assert r["bytes_out"] == 11 * GB
    assert r["monthly"][-1]["month"] == today.replace(day=1).isoformat()
    top = c.get(f"/api/v1/monitoring/usage/top/?month={month}").json()
    assert top[0]["pppoe_username"] == "rahim" and top[-1]["pppoe_username"] == "karim"
    assert c.get("/api/v1/monitoring/usage/top/?month=2026-13").status_code == 400
    assert c.get(f"/api/v1/monitoring/usage/top/?month={date(2020, 1, 1):%Y-%m}").json() == []
    billing = APIClient()
    b = get_user_model().objects.create_user(username="b1")
    b.roles.add(Role.objects.get(name="billing"))
    billing.force_authenticate(b)
    assert billing.get("/api/v1/monitoring/usage/top/").status_code == 403
