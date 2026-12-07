from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.connections.models import Connection
from apps.crm.models import Ticket, TicketCategory
from apps.customers.models import Customer
from apps.monitoring.models import Alert, DeviceHealth, Incident, RadiusSession
from apps.network.models import Device, OltPort, Onu
from apps.plans.models import Plan


def test_ticket_context_shows_connection_devices_onu_outage_and_dues(db):
    now = timezone.now()
    cust = Customer.objects.create(customer_code="C1", name="Rahim", phone="017")
    plan = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1)
    nas = Device.objects.create(type="mikrotik", name="NAS-1", mgmt_ip="10.0.0.1")
    DeviceHealth.objects.create(device=nas, status="up", last_checked_at=now)
    olt = Device.objects.create(type="olt", name="OLT-1", mgmt_ip="10.0.0.2")
    DeviceHealth.objects.create(device=olt, status="down")
    port = OltPort.objects.create(device=olt, port_no=3)
    conn = Connection.objects.create(
        customer=cust, plan=plan, pppoe_username="rahim", status="active", nas=nas
    )
    Connection.objects.create(customer=cust, plan=plan, pppoe_username="old", status="terminated")
    onu = Onu.objects.create(
        serial="VSOL1",
        olt_port=port,
        onu_index=1,
        status="offline",
        connection=conn,
        rx_power_dbm=Decimal("-28.50"),
    )
    RadiusSession.objects.create(
        connection=conn,
        acct_session_id="s1",
        nas_ip="10.0.0.1",
        framed_ip="100.64.0.9",
        mac="aa:bb:cc:dd:ee:ff",
        started_at=now - timedelta(hours=2),
        stopped_at=now,
        mac_mismatch=True,
    )
    Alert.objects.create(
        device=olt, kind="device_down", severity="critical", message="OLT down", opened_at=now
    )
    Alert.objects.create(
        device=olt, onu=onu, kind="onu_low_signal", severity="warning", message="low", opened_at=now
    )
    Incident.objects.create(
        device=olt, olt_port=port, started_at=now, affected_count=5, baseline_online=6
    )
    Invoice.objects.create(
        invoice_no="I1",
        customer=cust,
        connection=conn,
        period_month=date(2026, 11, 1),
        subtotal=500,
        total=500,
        due_date=date(2026, 11, 11),
        status="issued",
    )
    ticket = Ticket.objects.create(
        ticket_no="T1", customer=cust, category=TicketCategory.objects.create(name="X")
    )

    u = User.objects.create_user(username="n", password="x")
    u.roles.add(Role.objects.get(name="noc"))
    c = APIClient()
    c.force_authenticate(u)
    r = c.get(f"/api/v1/crm/tickets/{ticket.public_id}/context/")
    assert r.status_code == 200
    data = r.json()
    assert data["customer"]["name"] == "Rahim"
    assert [x["pppoe_username"] for x in data["connections"]] == ["rahim"]  # terminated hidden
    row = data["connections"][0]
    assert row["online_status"] == "offline" and row["plan"] == "20M"
    assert row["nas"] == {
        "name": "NAS-1",
        "type": "mikrotik",
        "status": "up",
        "last_checked_at": row["nas"]["last_checked_at"],
    }
    assert row["session"]["framed_ip"] == "100.64.0.9" and row["session"]["mac_mismatch"] is True
    assert row["onus"][0]["olt"]["status"] == "down" and row["onus"][0]["port_no"] == 3
    assert {a["kind"] for a in row["alerts"]} == {"device_down", "onu_low_signal"}
    assert row["outage"] is not None
    assert data["dues"]["open_invoices"] == 1 and data["dues"]["oldest_due_date"] == "2026-11-11"

    tech = User.objects.create_user(username="t", password="x")
    tech.roles.add(Role.objects.get(name="technician"))
    c.force_authenticate(tech)
    assert c.get(f"/api/v1/crm/tickets/{ticket.public_id}/context/").status_code == 403
