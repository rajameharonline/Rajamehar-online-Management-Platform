from datetime import date, datetime

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.connections.models import Connection
from apps.crm.models import Ticket, TicketCategory
from apps.customers.models import Customer
from apps.monitoring.models import Incident, IncidentConnection
from apps.monitoring.reports import downtime_report
from apps.network.models import Device, OltPort
from apps.plans.models import Plan


def at(*args):
    return timezone.make_aware(datetime(*args), timezone.get_current_timezone())


@pytest.fixture
def data(db):
    olt = Device.objects.create(type="olt", name="OLT-1", mgmt_ip="10.4.0.1")
    p1 = OltPort.objects.create(device=olt, port_no=1)
    p2 = OltPort.objects.create(device=olt, port_no=2)
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    conns = []
    for i in (1, 2, 3):
        cust = Customer.objects.create(customer_code=f"C{i}", name=f"Cust{i}", phone="017")
        conns.append(Connection.objects.create(customer=cust, plan=plan, pppoe_username=f"u{i}"))

    def inc(port, start, end, conn_list):
        i = Incident.objects.create(
            device=olt,
            olt_port=port,
            started_at=start,
            ended_at=end,
            affected_count=len(conn_list),
            baseline_online=5,
        )
        for c in conn_list:
            IncidentConnection.objects.create(incident=i, connection=c)

    inc(p1, at(2025, 3, 10, 10), at(2025, 3, 10, 11), conns[:2])  # 60 min
    inc(p1, at(2025, 2, 28, 23, 30), at(2025, 3, 1, 0, 30), conns[:1])  # 30 min inside March
    inc(p2, at(2025, 3, 31, 23), None, conns[2:])  # ongoing: 60 min inside March
    inc(p1, at(2025, 4, 2), at(2025, 4, 2, 1), conns)  # outside the period

    cat = TicketCategory.objects.create(name="T")

    def ticket(n, opened, due, closed, status="resolved"):
        Ticket.objects.create(
            ticket_no=f"T{n}",
            category=cat,
            opened_at=opened,
            sla_due_at=due,
            closed_at=closed,
            status=status,
        )

    ticket(1, at(2025, 3, 5), at(2025, 3, 6), at(2025, 3, 5, 12))  # met
    ticket(2, at(2025, 3, 5), at(2025, 3, 6), at(2025, 3, 7))  # breached (late)
    ticket(3, at(2025, 3, 5), at(2025, 3, 6), None, "open")  # breached (still open)
    ticket(4, at(2025, 3, 5), None, None, "open")  # no SLA policy
    ticket(5, at(2025, 4, 5), at(2025, 4, 6), None, "open")  # outside
    return conns


def test_downtime_clipped_to_period_per_port_and_connection(data):
    r = downtime_report(date(2025, 3, 1), date(2025, 3, 31))
    assert r["period_minutes"] == 31 * 24 * 60
    assert r["summary"] == {
        "incidents": 3,
        "ongoing": 1,
        "outage_minutes": 150.0,
        "affected_connections": 3,
        "connection_downtime_minutes": 210.0,
        "offline_connections": 0,
        "offline_minutes": 0,
    }
    ports = {p["port_no"]: p for p in r["ports"]}
    assert (ports[1]["incidents"], ports[1]["downtime_minutes"]) == (2, 90.0)
    assert ports[1]["availability_pct"] == round(100 * (1 - 90 / 44640), 3)
    assert ports[2]["downtime_minutes"] == 60.0
    by_user = {c["pppoe_username"]: c["downtime_minutes"] for c in r["connections"]}
    assert by_user == {"u1": 90.0, "u2": 60.0, "u3": 60.0}
    assert r["connections"][0]["pppoe_username"] == "u1"  # worst first
    assert r["tickets"] == {
        "total": 4,
        "met": 1,
        "breached": 2,
        "pending": 0,
        "no_sla": 1,
        "met_pct": 33.3,
    }


def test_report_api_params_defaults_and_rbac(data):
    User = get_user_model()

    def client(role):
        u = User.objects.create_user(username=f"r-{role}", password="x")
        u.roles.add(Role.objects.get(name=role))
        c = APIClient()
        c.force_authenticate(u)
        return c

    noc = client("noc")
    r = noc.get("/api/v1/monitoring/reports/downtime/?start=2025-03-01&end=2025-03-31")
    assert r.status_code == 200 and r.json()["summary"]["incidents"] == 3
    assert r.json()["start"] == "2025-03-01"
    today = timezone.localdate()
    d = noc.get("/api/v1/monitoring/reports/downtime/").json()
    assert d["start"] == str(today.replace(day=1)) and d["end"] == str(today)
    bad = noc.get("/api/v1/monitoring/reports/downtime/?start=2025-03-31&end=2025-03-01")
    assert bad.status_code == 400
    too_long = noc.get("/api/v1/monitoring/reports/downtime/?start=2023-01-01&end=2025-03-01")
    assert too_long.status_code == 400
    assert client("billing").get("/api/v1/monitoring/reports/downtime/").status_code == 403
