from datetime import date
from decimal import Decimal

from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer, Zone
from apps.network.models import Device
from apps.plans.models import Plan

URL = "/api/v1/customers/zones/"


def staff(role):
    u = User.objects.create_user(username=f"z-{role}", password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_zone_tree_stats_roll_up_and_customer_filter(db):
    admin = staff("admin")
    r = admin.post(URL, {"name": "ঢাকা", "type": "branch"}, format="json")
    assert r.status_code == 201, r.data
    branch = Zone.objects.get(pk=r.data["id"])
    pop = Zone.objects.create(name="মিরপুর POP", type="pop", parent=branch)
    area = Zone.objects.create(name="সেকশন ১০", type="area", parent=pop)
    other = Zone.objects.create(name="চট্টগ্রাম", type="branch")
    plan = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1)
    c1 = Customer.objects.create(customer_code="C1", name="A", phone="1", zone=area)
    Customer.objects.create(customer_code="C2", name="B", phone="2", zone=pop)
    Customer.objects.create(customer_code="C3", name="C", phone="3", zone=other)
    conn = Connection.objects.create(customer=c1, plan=plan, pppoe_username="u1", status="active")
    Device.objects.create(type="olt", name="OLT1", mgmt_ip="10.0.0.1", zone=pop)
    Invoice.objects.create(
        invoice_no="I1",
        customer=c1,
        connection=conn,
        period_month=date(2026, 12, 1),
        subtotal=Decimal("500"),
        total=Decimal("500"),
        paid_amount=Decimal("200"),
        status="partial",
        due_date=date(2026, 12, 10),
    )

    rows = {z["name"]: z for z in admin.get(URL).data}
    assert rows["ঢাকা"]["stats"] == {
        "customers": 2,
        "active_connections": 1,
        "devices": 1,
        "dues": "300.00",
    }
    assert rows["সেকশন ১০"]["stats"]["customers"] == 1
    assert rows["চট্টগ্রাম"]["stats"]["dues"] == "0.00"

    codes = {
        c["customer_code"]
        for c in staff("support").get(f"/api/v1/customers/?zone={branch.pk}").data["results"]
    }
    assert codes == {"C1", "C2"}

    # hierarchy rules: no branch under a POP, no cycles, no duplicate names under one parent
    assert admin.post(URL, {"name": "X", "type": "branch", "parent": pop.pk}).status_code == 400
    assert admin.patch(f"{URL}{branch.pk}/", {"parent": area.pk}).status_code == 400
    dup = {"name": "মিরপুর pop", "type": "pop", "parent": branch.pk}
    assert admin.post(URL, dup).status_code == 400
    # deletion only when empty
    assert admin.delete(f"{URL}{pop.pk}/").status_code == 409
    empty = Zone.objects.create(name="খালি", type="area", parent=pop)
    assert admin.delete(f"{URL}{empty.pk}/").status_code == 204
    assert AuditLog.objects.filter(entity="zone", action="delete", entity_id=str(empty.pk)).exists()
    assert AuditLog.objects.filter(entity="zone", action="create").exists()


def test_zone_rbac(db):
    tech = staff("technician")
    r = tech.get(URL)
    assert r.status_code == 200 and all(z["stats"] is None for z in r.data)
    assert staff("billing").post(URL, {"name": "Y", "type": "branch"}).status_code == 403
    assert APIClient().get(URL).status_code == 401
