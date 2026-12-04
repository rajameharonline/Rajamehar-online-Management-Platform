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


def test_expire_task(active_conn):
    assert expire_stale_pending_payments() == 0
