from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.crm.models import Lead, Ticket, TicketCategory, WorkOrder
from apps.crm.services import create_ticket
from apps.customers.models import Customer
from apps.network.models import Device, OltPort, Onu
from apps.plans.models import Plan

URL = "/api/v1/crm/work-orders/"


def client(username, *roles):
    u = User.objects.create_user(username=username, password="x")
    for r in roles:
        u.roles.add(Role.objects.get(name=r))
    c = APIClient()
    c.force_authenticate(u)
    return c


def setup_world():
    cust = Customer.objects.create(customer_code="C1", name="Rahim", phone="017", address="Road 1")
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    conn = Connection.objects.create(customer=cust, plan=plan, pppoe_username="rahim")
    ticket = create_ticket(
        cust, TicketCategory.objects.create(name="Fault"), "high", connection=conn
    )
    port = OltPort.objects.create(
        device=Device.objects.create(type="olt", name="OLT", mgmt_ip="10.9.0.1"), port_no=1
    )
    free = Onu.objects.create(serial="FREE1", olt_port=port, onu_index=1)
    other = Connection.objects.create(customer=cust, plan=plan, pppoe_username="other")
    taken = Onu.objects.create(serial="TAKEN1", olt_port=port, onu_index=2, connection=other)
    return cust, conn, ticket, free, taken


def test_repair_flow_from_ticket_with_onu_binding_and_technician_scope(db):
    cust, conn, ticket, free, taken = setup_world()
    sup = client("sup", "support")
    tech = client("tech1", "technician")
    client("tech2", "technician")
    other_tech = APIClient()
    other_tech.force_authenticate(User.objects.get(username="tech2"))

    r = sup.post(URL, {"kind": "repair", "ticket": str(ticket.public_id), "description": "no link"})
    assert r.status_code == 201, r.json()
    wo = r.json()
    assert wo["wo_no"].startswith("WO-") and wo["status"] == "pending"
    assert (wo["customer_name"], wo["pppoe_username"], wo["address"]) == (
        "Rahim",
        "rahim",
        "Road 1",
    )
    wid = wo["id"]

    assert tech.post(URL, {"kind": "repair", "customer": str(cust.public_id)}).status_code == 403
    assert sup.get(f"{URL}technicians/").json()[0]["username"] == "tech1"
    when = (timezone.now() + timedelta(hours=2)).isoformat()
    bad = sup.post(f"{URL}{wid}/assign/", {"technician": "sup", "scheduled_at": when})
    assert bad.status_code == 400  # support staff is not a technician
    r = sup.post(f"{URL}{wid}/assign/", {"technician": "tech1", "scheduled_at": when})
    assert r.status_code == 200 and r.json()["status"] == "scheduled"

    # each technician sees only their own work orders; others' are 404, not 403
    assert tech.get(URL).json()["count"] == 1
    assert other_tech.get(URL).json()["count"] == 0
    assert other_tech.post(f"{URL}{wid}/start/").status_code == 404
    assert tech.post(f"{URL}{wid}/cancel/", {"reason": "x"}).status_code == 403

    assert tech.post(f"{URL}{wid}/complete/", {"result": "x"}).status_code == 409  # not started
    assert tech.post(f"{URL}{wid}/start/").json()["status"] == "in_progress"
    r = tech.post(f"{URL}{wid}/complete/", {"result": "fiber spliced", "onu_serial": "taken1"})
    assert r.status_code == 409  # another customer's ONU is never moved
    r = tech.post(f"{URL}{wid}/complete/", {"result": "fiber spliced", "onu_serial": "free1"})
    assert r.status_code == 200 and r.json()["status"] == "done"
    assert r.json()["onu_serial"] == "FREE1"
    free.refresh_from_db()
    taken.refresh_from_db()
    assert free.connection == conn and taken.connection.pppoe_username == "other"
    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.OPEN  # support closes it after confirming
    assert ticket.events.filter(body__contains="fiber spliced").exists()
    assert sup.post(f"{URL}{wid}/cancel/", {"reason": "late"}).status_code == 409
    actions = set(AuditLog.objects.filter(entity="work_order").values_list("action", flat=True))
    assert actions == {"create", "assign", "start", "complete"}


def test_survey_from_lead_cancel_filters_and_validation(db):
    cust, conn, ticket, *_ = setup_world()
    sup = client("sup", "support")
    client("tech1", "technician")
    lead = Lead.objects.create(name="New guy", phone="018")

    assert sup.post(URL, {"kind": "survey"}).status_code == 409  # nothing to work for
    other = Customer.objects.create(customer_code="C2", name="X", phone="1")
    mismatch = {
        "kind": "install",
        "customer": str(other.public_id),
        "connection": str(conn.public_id),
    }
    assert sup.post(URL, mismatch).status_code == 409

    wid = sup.post(URL, {"kind": "survey", "lead": lead.pk}).json()["id"]
    when = timezone.now().isoformat()
    sup.post(f"{URL}{wid}/assign/", {"technician": "tech1", "scheduled_at": when})
    today = timezone.localdate().isoformat()
    assert sup.get(f"{URL}?date={today}&technician=tech1").json()["count"] == 1
    assert sup.get(f"{URL}?lead={lead.pk}").json()["results"][0]["lead_phone"] == "018"
    wo = WorkOrder.objects.get(public_id=wid)
    tech = APIClient()
    tech.force_authenticate(User.objects.get(username="tech1"))
    tech.post(f"{URL}{wid}/start/")
    tech.post(f"{URL}{wid}/complete/", {"result": "fiber reachable, 120 m"})
    lead.refresh_from_db()
    assert lead.status == Lead.Status.SURVEYED

    wid2 = sup.post(URL, {"kind": "repair", "customer": str(cust.public_id)}).json()["id"]
    r = sup.post(f"{URL}{wid2}/cancel/", {"reason": "customer not home"})
    assert r.json()["status"] == "cancelled" and r.json()["cancel_reason"] == "customer not home"
    assert sup.get(f"{URL}?open=true").json()["count"] == 0
    assert sup.get(f"{URL}?status=done,cancelled").json()["count"] == 2
    assert client("bill", "billing").get(URL).status_code == 403
    assert wo.wo_no.startswith("WO-")
