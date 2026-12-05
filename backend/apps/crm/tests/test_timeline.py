from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.services import generate_invoice
from apps.connections.models import Connection
from apps.connections.services import change_status
from apps.crm.models import TicketCategory
from apps.crm.services import change_ticket_status, create_ticket
from apps.crm.work_orders import create_work_order
from apps.customers.models import Customer
from apps.notifications.models import Message
from apps.payments.services import record_payment
from apps.plans.models import Plan, PlanPrice


def staff(username, role):
    u = User.objects.create_user(username=username, password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return u, c


def test_timeline_merges_every_source_newest_first_and_pages(
    db, django_capture_on_commit_callbacks
):
    u, sup = staff("sup", "support")
    cust = Customer.objects.create(customer_code="C1", name="Rahim", phone="017")
    other = Customer.objects.create(customer_code="C2", name="Other", phone="018")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    conn = Connection.objects.create(customer=cust, plan=plan, pppoe_username="rahim")
    with django_capture_on_commit_callbacks(execute=True):
        change_status(conn, "active", by=u, reason="new")
    generate_invoice(conn, date(2026, 12, 1))
    record_payment(cust, Decimal("500"), "cash", received_by=u)
    record_payment(other, Decimal("1"), "cash", received_by=u)  # another customer: excluded
    t = create_ticket(cust, TicketCategory.objects.create(name="F"), "low", by=u)
    create_work_order("repair", by=u, ticket=t)
    change_ticket_status(t, "resolved", by=u)
    Message.objects.create(
        customer=cust,
        channel="email",
        template_code="x",
        to_addr="a@b.c",
        subject="বিল",
        body="secret body",
        status="sent",
        sent_at=timezone.now(),
    )
    r = sup.post(
        "/api/v1/crm/calls/",
        {"customer": str(cust.public_id), "direction": "inbound", "summary": "asked about bill"},
    )
    assert r.status_code == 201

    items = sup.get(f"/api/v1/crm/customers/{cust.public_id}/timeline/").json()
    kinds = [i["kind"] for i in items]
    assert set(kinds) == {
        "status",
        "invoice",
        "payment",
        "ticket_open",
        "ticket_close",
        "work_order",
        "message",
        "call",
    }
    ats = [i["at"] for i in items]
    assert ats == sorted(ats, reverse=True)
    assert all("secret body" not in str(i) for i in items)  # message bodies never shown
    assert next(i for i in items if i["kind"] == "payment")["amount"] == "500.00"
    older = sup.get(f"/api/v1/crm/customers/{cust.public_id}/timeline/", {"before": items[2]["at"]})
    assert len(older.json()) == len(items) - 3
    assert (
        sup.get(f"/api/v1/crm/customers/{cust.public_id}/timeline/?before=bad").status_code == 400
    )
    assert (
        staff("noc1", "noc")[1].get(f"/api/v1/crm/customers/{cust.public_id}/timeline/").status_code
        == 403
    )


def test_follow_ups_due_mine_and_done(db):
    u, sup = staff("sup", "support")
    _, bill = staff("bill", "billing")
    cust = Customer.objects.create(customer_code="C1", name="Rahim", phone="017")
    base = {"customer": str(cust.public_id), "direction": "outbound", "summary": "s"}
    past = (timezone.now() - timedelta(minutes=1)).isoformat()
    assert sup.post("/api/v1/crm/calls/", {**base, "follow_up_at": past}).status_code == 400
    soon = (timezone.now() + timedelta(minutes=5)).isoformat()
    later = (timezone.now() + timedelta(days=3)).isoformat()
    a = sup.post("/api/v1/crm/calls/", {**base, "follow_up_at": soon}).json()
    sup.post("/api/v1/crm/calls/", {**base, "follow_up_at": later})
    sup.post("/api/v1/crm/calls/", base)
    due = sup.get("/api/v1/crm/calls/?follow_up=due").json()["results"]
    assert [d["id"] for d in due] == [a["id"]]
    assert bill.get("/api/v1/crm/calls/?follow_up=due").json()["count"] == 0  # only my own
    assert bill.post(f"/api/v1/crm/calls/{a['id']}/done/").status_code == 403
    r = sup.post(f"/api/v1/crm/calls/{a['id']}/done/")
    assert r.status_code == 200 and r.json()["follow_up_done_at"]
    assert sup.get("/api/v1/crm/calls/?follow_up=due").json()["count"] == 0
    assert sup.patch(f"/api/v1/crm/calls/{a['id']}/", {"summary": "x"}).status_code in (404, 405)
    assert sup.get(f"/api/v1/crm/calls/?customer={cust.public_id}").json()["count"] == 3
