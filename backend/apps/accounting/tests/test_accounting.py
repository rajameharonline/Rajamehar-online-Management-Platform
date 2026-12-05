from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounting.models import ExpenseCategory
from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.billing.services import approve_adjustment, create_adjustment, generate_invoice
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.payments.services import record_payment
from apps.plans.models import Plan, PlanPrice

E = "/api/v1/accounting/expenses/"
C = "/api/v1/accounting/cash-closings/"


def staff(username, role):
    u = User.objects.create_user(username=username, password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return u, c


def expense(client, key, **kw):
    cat = ExpenseCategory.objects.get(name="অন্যান্য")
    body = {
        "category": cat.pk,
        "amount": "100.00",
        "spent_on": str(timezone.localdate()),
        "paid_via": "cash",
    }
    return client.post(E, {**body, **kw}, format="json", HTTP_IDEMPOTENCY_KEY=key)


def make_invoice():
    cust = Customer.objects.create(customer_code="C1", name="Rahim", phone="017")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    conn = Connection.objects.create(customer=cust, plan=plan, pppoe_username="u", status="active")
    inv, _ = generate_invoice(conn, timezone.localdate().replace(day=1))
    return cust, inv


def test_expenses_idempotent_immutable_and_voided_by_admin_only(db):
    _, bill = staff("bill", "billing")
    _, admin = staff("adm", "admin")
    assert bill.post(E, {}, format="json").status_code == 400  # no Idempotency-Key
    r = expense(bill, "k1")
    assert r.status_code == 201 and r.json()["category_name"] == "অন্যান্য"
    assert expense(bill, "k1").json()["id"] == r.json()["id"]  # retried request: same row
    future = str(timezone.localdate() + timedelta(days=1))
    assert expense(bill, "k2", spent_on=future).status_code == 409
    assert expense(bill, "k3", amount="0").status_code == 400
    eid = r.json()["id"]
    assert bill.patch(f"{E}{eid}/", {"amount": "1"}, format="json").status_code == 405
    assert bill.delete(f"{E}{eid}/").status_code == 405
    assert bill.post(f"{E}{eid}/void/", {"reason": "x"}).status_code == 403
    v = admin.post(f"{E}{eid}/void/", {"reason": "duplicate entry"})
    assert v.status_code == 200 and v.json()["voided_by"] == "adm"
    assert admin.post(f"{E}{eid}/void/", {"reason": "again"}).status_code == 409
    assert bill.get(E).json()["count"] == 0 and bill.get(f"{E}?voided=true").json()["count"] == 1
    assert staff("sup", "support")[1].get(E).status_code == 403
    assert set(AuditLog.objects.filter(entity="expense").values_list("action", flat=True)) == {
        "create",
        "void",
    }


def test_cash_closing_expected_difference_and_scope(db):
    cashier, bill = staff("cashier1", "billing")
    _, other = staff("cashier2", "billing")
    _, admin = staff("adm", "admin")
    cust, _ = make_invoice()
    record_payment(cust, Decimal("500"), "cash", received_by=cashier)
    record_payment(cust, Decimal("300"), "cash", received_by=cashier)
    record_payment(cust, Decimal("999"), "bank", received_by=cashier)  # not cash
    record_payment(cust, Decimal("50"), "cash", received_by=User.objects.get(username="cashier2"))
    eid = expense(bill, "e1").json()["id"]

    s = bill.get(f"{C}today/").json()
    assert (s["cash_received"], s["cash_expenses"], s["expected_cash"]) == (
        "800.00",
        "100.00",
        "700.00",
    )
    assert s["payments_count"] == 2 and s["closing"] is None
    assert bill.get(f"{C}today/?cashier=cashier2").status_code == 400  # not an admin
    assert admin.get(f"{C}today/?cashier=cashier2").json()["expected_cash"] == "50.00"

    today = str(timezone.localdate())
    r = bill.post(C, {"business_date": today, "counted_cash": "650.00", "note": "short"})
    assert r.status_code == 201 and r.json()["difference"] == "-50.00"
    assert bill.post(C, {"business_date": today, "counted_cash": "700"}).status_code == 409
    future = str(timezone.localdate() + timedelta(days=1))
    assert other.post(C, {"business_date": future, "counted_cash": "0"}).status_code == 409
    assert bill.get(f"{C}today/").json()["closing"]["counted_cash"] == "650.00"
    assert admin.post(f"{E}{eid}/void/", {"reason": "x"}).status_code == 409  # day closed
    assert other.get(C).json()["count"] == 0 and admin.get(C).json()["count"] == 1
    r = admin.post(C, {"business_date": today, "counted_cash": "50", "cashier": "cashier2"})
    assert (
        r.status_code == 201
        and r.json()["cashier"] == "cashier2"
        and r.json()["closed_by"] == "adm"
    )


def test_pnl_and_dues_reports(db):
    u, bill = staff("bill", "billing")
    approver = staff("adm", "admin")[0]
    cust, inv = make_invoice()
    record_payment(cust, Decimal("200"), "cash", received_by=u)
    for kind, amount in (("late_fee", "50"), ("discount", "30")):
        approve_adjustment(create_adjustment(inv, kind, Decimal(amount), "r", u), approver)
    expense(bill, "e1", amount="120.00")
    inv.refresh_from_db()

    p = bill.get("/api/v1/accounting/reports/pnl/").json()
    total, vat = Decimal(p["revenue"]["invoiced"]), Decimal(p["revenue"]["vat"])
    assert total == inv.total and vat == inv.vat
    net = inv.total - inv.vat + 50 - 30
    assert Decimal(p["revenue"]["net"]) == net and Decimal(p["profit"]) == net - 120
    assert p["cash"]["collected"] == "200.00" and p["cash"]["by_method"][0]["count"] == 1
    assert p["expenses"]["by_category"] == [{"category": "অন্যান্য", "amount": "120.00"}]
    assert (
        bill.get("/api/v1/accounting/reports/pnl/?start=2026-12-05&end=2026-12-01").status_code
        == 400
    )

    d = bill.get("/api/v1/accounting/reports/dues/").json()
    assert Decimal(d["total"]) == inv.total - 200 == sum(Decimal(v) for v in d["buckets"].values())
    assert d["customers"][0]["customer_code"] == "C1" and d["customers_count"] == 1
    Invoice.objects.filter(pk=inv.pk).update(status="paid", paid_amount=inv.total)
    assert bill.get("/api/v1/accounting/reports/dues/").json()["total"] == "0.00"
    assert staff("noc1", "noc")[1].get("/api/v1/accounting/reports/pnl/").status_code == 403
