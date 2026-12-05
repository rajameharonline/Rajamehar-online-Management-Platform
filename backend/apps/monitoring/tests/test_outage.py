import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.connections.models import Connection
from apps.crm.models import Ticket
from apps.customers.models import Customer
from apps.monitoring.models import Alert, Incident
from apps.monitoring.olt import apply_readings
from apps.network.models import Device, Onu
from apps.notifications.models import Message
from apps.plans.models import Plan
from integrations.olt import OnuReading

User = get_user_model()


@pytest.fixture
def olt(db):
    return Device.objects.create(type="olt", name="OLT-1", mgmt_ip="10.2.0.1")


def poll(olt, port1_online: int, port1_total: int = 5, port2_online: int = 2):
    readings = [
        OnuReading(1, i, f"P1-{i}", "online" if i <= port1_online else "offline")
        for i in range(1, port1_total + 1)
    ] + [OnuReading(2, i, f"P2-{i}", "online" if i <= port2_online else "offline") for i in (1, 2)]
    return apply_readings(olt, readings)


def bind_connections():
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    for i in (1, 2):
        c = Customer.objects.create(customer_code=f"C{i}", name=f"Cust{i}", phone="017")
        conn = Connection.objects.create(customer=c, plan=plan, pppoe_username=f"user{i}")
        Onu.objects.filter(serial=f"P1-{i}").update(connection=conn)


def test_port_outage_opens_incident_ticket_alert_then_ends(olt, django_capture_on_commit_callbacks):
    noc = User.objects.create_user(username="noc1", password="x", email="noc@example.com")
    noc.roles.add(Role.objects.get(name="noc"))
    assert poll(olt, 5)["incidents_opened"] == 0  # first poll: nothing was online before
    bind_connections()
    with django_capture_on_commit_callbacks(execute=True):
        stats = poll(olt, 1)  # 4 of 5 dropped = 80%
    assert stats["incidents_opened"] == 1
    inc = Incident.objects.get()
    assert (inc.olt_port.port_no, inc.affected_count, inc.baseline_online) == (1, 4, 5)
    # P1-1 stayed online, so only user2's connection is affected
    assert [ic.connection.pppoe_username for ic in inc.connections.all()] == ["user2"]
    ticket = Ticket.objects.get(incident=inc)
    assert ticket.customer is None and ticket.priority == "critical" and ticket.status == "open"
    alert = Alert.objects.get(kind="pon_outage")
    assert alert.severity == "critical" and alert.resolved_at is None
    assert Message.objects.filter(template_code="alert_opened", to_addr="noc@example.com").exists()

    assert poll(olt, 1)["incidents_opened"] == 0  # still out: no duplicate
    assert poll(olt, 2)["incidents_ended"] == 0  # 2/5 < half of baseline
    with django_capture_on_commit_callbacks(execute=True):
        assert poll(olt, 3)["incidents_ended"] == 1
    inc.refresh_from_db()
    ticket.refresh_from_db()
    alert.refresh_from_db()
    assert inc.ended_at and ticket.status == "resolved" and alert.resolved_at


def test_small_or_partial_drops_are_not_outages(olt):
    poll(olt, 5, port2_online=2)
    assert poll(olt, 2, port2_online=0)["incidents_opened"] == 0  # 3/5 = 60%; port 2 has < 4
    assert not Incident.objects.exists()


def test_staff_closed_ticket_not_reopened_and_api(olt):
    poll(olt, 5)
    poll(olt, 0)
    inc = Incident.objects.get()
    ticket = Ticket.objects.get(incident=inc)
    ticket.status = "closed"
    ticket.save()
    poll(olt, 5)
    ticket.refresh_from_db()
    assert ticket.status == "closed"

    sup = User.objects.create_user(username="s1", password="x")
    sup.roles.add(Role.objects.get(name="support"))
    c = APIClient()
    c.force_authenticate(sup)
    row = c.get("/api/v1/monitoring/incidents/").json()["results"][0]
    assert row["port_no"] == 1 and row["ticket_no"] == ticket.ticket_no and row["ended_at"]
    assert c.get("/api/v1/monitoring/incidents/?open=true").json()["count"] == 0
    t = c.get(f"/api/v1/crm/tickets/{ticket.public_id}/").json()
    assert t["customer"] is None and t["incident"] == inc.pk
