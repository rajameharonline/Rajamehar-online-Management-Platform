from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.billing.tasks import generate_monthly_invoices_task
from apps.connections.models import Connection
from apps.customers.models import Customer
from apps.payments.tasks import expire_stale_pending_payments
from apps.plans.models import Plan, PlanPrice


def client_for(role: str | None):
    user = User.objects.create_user(username=f"u-{role}", password="x")
    if role:
        user.roles.add(Role.objects.get_or_create(name=role)[0])
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.mark.django_db
def test_requires_auth_and_role():
    assert APIClient().get("/api/v1/customers/").status_code == 401
    assert client_for("noc").get("/api/v1/customers/").status_code == 403
    assert client_for("support").get("/api/v1/customers/").status_code == 200


@pytest.mark.django_db
def test_customer_crud_uses_public_id_and_soft_delete():
    c = client_for("admin")
    r = c.post("/api/v1/customers/", {"customer_code": "C9", "name": "A", "phone": "017"})
    assert r.status_code == 201
    uid = r.json()["id"]
    assert c.get("/api/v1/customers/?search=017").json()["count"] == 1
    assert c.delete(f"/api/v1/customers/{uid}/").status_code == 204
    assert c.get("/api/v1/customers/").json()["count"] == 0
    assert Customer.objects.filter(customer_code="C9").exists()


@pytest.mark.django_db
def test_plan_price_history():
    c = client_for("admin")
    pid = c.post(
        "/api/v1/plans/",
        {"name": "P", "download_kbps": 1, "upload_kbps": 1, "billing_type": "postpaid"},
    ).json()["id"]
    r = c.post(
        f"/api/v1/plans/{pid}/prices/",
        {"price": "300", "vat_pct": "5", "effective_from": "2026-01-01"},
    )
    assert r.status_code == 201
    assert len(c.get(f"/api/v1/plans/{pid}/").json()["prices"]) == 1


@pytest.fixture
def active_conn(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    return Connection.objects.create(customer=cust, plan=plan, pppoe_username="u", status="active")


def test_invoice_task_idempotent_and_api_readonly(active_conn):
    assert generate_monthly_invoices_task("2026-12-15") == 1
    assert generate_monthly_invoices_task("2026-12-01") == 0
    c = client_for("billing")
    assert c.get("/api/v1/billing/invoices/").json()["count"] == 1
    assert c.post("/api/v1/billing/invoices/", {}).status_code == 405


def test_invoice_detail_exposes_lines(active_conn):
    generate_monthly_invoices_task("2026-12-01")
    c = client_for("billing")
    inv = c.get("/api/v1/billing/invoices/").json()["results"][0]
    detail = c.get(f"/api/v1/billing/invoices/{inv['id']}/").json()
    assert detail["connection"] == str(active_conn.public_id)
    assert len(detail["lines"]) == 1
    assert detail["lines"][0]["amount"]
    # fields the printable invoice needs
    assert (detail["customer_name"], detail["customer_code"]) == ("T", "C1")
    assert detail["customer_phone"] == "017" and detail["pppoe_username"] == "u"
    assert detail["issued_at"]


def test_company_info_for_print(db, settings):
    settings.COMPANY = {"name": "ISP", "address": "", "phone": "01", "email": "", "bin": "B1"}
    assert APIClient().get("/api/v1/core/company/").status_code == 401
    r = client_for(None).get("/api/v1/core/company/")
    assert r.status_code == 200 and r.json()["bin"] == "B1"


def test_payment_detail_shows_allocations(active_conn):
    generate_monthly_invoices_task("2026-12-01")
    c = client_for("billing")
    body = {"customer": str(active_conn.customer.public_id), "amount": "500", "method": "cash"}
    pay = c.post(
        "/api/v1/payments/", body, format="json", headers={"Idempotency-Key": "pd1"}
    ).json()
    r = c.get(f"/api/v1/payments/{pay['id']}/")
    assert r.status_code == 200
    data = r.json()
    assert data["received_by"] == "u-billing"
    assert len(data["allocations"]) == 1
    assert data["allocations"][0]["amount"] == "500.00"
    assert data["customer_code"] == "C1" and data["trx_id"] is None  # cash: no gateway txn


def test_payment_api_idempotency(active_conn):
    generate_monthly_invoices_task("2026-12-01")
    c = client_for("billing")
    body = {"customer": str(active_conn.customer.public_id), "amount": "500", "method": "cash"}
    assert c.post("/api/v1/payments/", body, format="json").status_code == 400  # no key
    r1 = c.post("/api/v1/payments/", body, format="json", headers={"Idempotency-Key": "k"})
    r2 = c.post("/api/v1/payments/", body, format="json", headers={"Idempotency-Key": "k"})
    assert r1.status_code == r2.status_code == 201 and r1.json()["id"] == r2.json()["id"]
    assert Invoice.objects.get().status == "paid"
    assert client_for("support").post("/api/v1/payments/", body, format="json").status_code == 403


def test_payment_list_is_readable_by_support_filtered_by_customer(active_conn):
    c = client_for("billing")
    body = {"customer": str(active_conn.customer.public_id), "amount": "500", "method": "cash"}
    c.post("/api/v1/payments/", body, format="json", headers={"Idempotency-Key": "k2"})
    support = client_for("support")
    r = support.get(f"/api/v1/payments/?customer={active_conn.customer.public_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1 and data["results"][0]["customer"] == str(
        active_conn.customer.public_id
    )
    assert client_for("noc").get("/api/v1/payments/").status_code == 403


def test_expire_task(active_conn):
    assert expire_stale_pending_payments() == 0


@pytest.mark.django_db
def test_audit_covers_customer_plan_connection_payment_writes():
    """Regression: every staff write to money/network-adjacent entities must be audited."""
    from apps.core.models import AuditLog

    admin = client_for("admin")
    cust = admin.post(
        "/api/v1/customers/", {"customer_code": "AUD1", "name": "Audit", "phone": "019"}
    ).json()
    assert AuditLog.objects.filter(entity="customer", action="create").exists()
    admin.patch(f"/api/v1/customers/{cust['id']}/", {"name": "Audit2"}, format="json")
    assert AuditLog.objects.filter(entity="customer", action="update").exists()
    admin.delete(f"/api/v1/customers/{cust['id']}/")
    assert AuditLog.objects.filter(entity="customer", action="delete").exists()

    plan = admin.post(
        "/api/v1/plans/",
        {"name": "AuditPlan", "download_kbps": 1, "upload_kbps": 1, "billing_type": "postpaid"},
    ).json()
    assert AuditLog.objects.filter(entity="plan", action="create").exists()
    admin.post(
        f"/api/v1/plans/{plan['id']}/prices/", {"price": "100", "effective_from": "2026-01-01"}
    )
    assert AuditLog.objects.filter(entity="plan", action="add_price").exists()
    admin.delete(f"/api/v1/plans/{plan['id']}/")
    assert AuditLog.objects.filter(entity="plan", action="delete").exists()

    cust2 = admin.post(
        "/api/v1/customers/", {"customer_code": "AUD2", "name": "Audit3", "phone": "020"}
    ).json()
    plan2 = admin.post(
        "/api/v1/plans/",
        {"name": "AuditPlan2", "download_kbps": 1, "upload_kbps": 1, "billing_type": "postpaid"},
    ).json()
    conn = admin.post(
        "/api/v1/connections/",
        {"customer": cust2["id"], "plan": plan2["id"], "pppoe_username": "audituser"},
        format="json",
    ).json()
    assert AuditLog.objects.filter(entity="connection", action="create").exists()
    admin.post(f"/api/v1/connections/{conn['id']}/activate/", {"reason": "install"})
    assert AuditLog.objects.filter(entity="connection", action="activate").exists()
    admin.post(
        f"/api/v1/connections/{conn['id']}/macs/", {"mac": "AA:BB:CC:DD:EE:01"}, format="json"
    )
    assert AuditLog.objects.filter(entity="connection", action="add_mac").exists()
    admin.patch(f"/api/v1/connections/{conn['id']}/", {"billing_day": 5}, format="json")
    assert AuditLog.objects.filter(entity="connection", action="update").exists()

    billing = client_for("billing")
    pay = billing.post(
        "/api/v1/payments/",
        {"customer": cust2["id"], "amount": "10", "method": "cash"},
        format="json",
        headers={"Idempotency-Key": "aud1"},
    )
    assert pay.status_code == 201
    assert AuditLog.objects.filter(entity="payment", action="create").exists()


def test_adjustment_requires_approval_before_posting_to_ledger(active_conn):
    generate_monthly_invoices_task("2026-12-01")
    billing = client_for("billing")
    inv = billing.get("/api/v1/billing/invoices/").json()["results"][0]
    body = {"invoice": inv["id"], "kind": "discount", "amount": "50", "reason": "loyalty"}
    r = billing.post("/api/v1/billing/adjustments/", body, format="json")
    assert r.status_code == 201
    adj = r.json()
    assert adj["approved_by"] is None
    from apps.billing.selectors import current_balance

    assert current_balance(active_conn.customer) == Decimal(inv["total"])  # not posted yet

    # billing role cannot approve (admin-only), and cannot approve its own proposal
    assert billing.post(f"/api/v1/billing/adjustments/{adj['id']}/approve/").status_code == 403

    admin = client_for("admin")
    r = admin.post(f"/api/v1/billing/adjustments/{adj['id']}/approve/")
    assert r.status_code == 200
    assert r.json()["approved_by"] == "u-admin"
    assert current_balance(active_conn.customer) == Decimal(inv["total"]) - Decimal("50")

    # already approved
    assert admin.post(f"/api/v1/billing/adjustments/{adj['id']}/approve/").status_code == 409
    from apps.core.models import AuditLog

    assert AuditLog.objects.filter(entity="adjustment", action="approve").exists()


def test_adjustment_late_fee_increases_balance(active_conn):
    generate_monthly_invoices_task("2026-12-01")
    billing = client_for("billing")
    inv = billing.get("/api/v1/billing/invoices/").json()["results"][0]
    body = {"invoice": inv["id"], "kind": "late_fee", "amount": "25", "reason": "overdue"}
    adj = billing.post("/api/v1/billing/adjustments/", body, format="json").json()
    client_for("admin").post(f"/api/v1/billing/adjustments/{adj['id']}/approve/")
    from apps.billing.selectors import current_balance

    assert current_balance(active_conn.customer) == Decimal(inv["total"]) + Decimal("25")
