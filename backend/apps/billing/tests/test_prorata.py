from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Adjustment, Invoice
from apps.billing.prorata import PlanChangeError, change_plan, quote
from apps.billing.selectors import current_balance
from apps.billing.services import generate_invoice, generate_monthly_invoices
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.plans.models import Plan, PlanPrice

DEC = date(2026, 12, 1)
DAY_11 = date(2026, 12, 11)  # 21 of 31 days left, today included


def plan(name, price, vat="5"):
    p = Plan.objects.create(name=name, upload_kbps=1, download_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=p, price=Decimal(price), vat_pct=Decimal(vat), effective_from=DEC)
    return p


@pytest.fixture
def conn(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    return Connection.objects.create(
        customer=cust, plan=plan("10M", "500"), pppoe_username="u1", status="active"
    )


def test_upgrade_issues_prorata_invoice_and_next_month_uses_new_plan(conn):
    generate_invoice(conn, DEC)  # 500 + 25 VAT
    fast = plan("20M", "800")
    q = quote(conn, fast, DAY_11)
    assert (q["days_remaining"], q["days_in_month"]) == (21, 31)
    assert q["net"] == Decimal("203.23")  # 300 * 21/31
    assert q["vat"] == Decimal("10.16")  # (40 - 25) * 21/31
    change = change_plan(conn, fast, "customer asked", today=DAY_11)
    inv = change.invoice
    assert (
        inv.kind == "prorata" and inv.invoice_no.endswith("-P1") and inv.total == Decimal("213.39")
    )
    assert inv.due_date == date(2026, 12, 21) and inv.lines.get().amount == Decimal("203.23")
    assert current_balance(conn.customer) == Decimal("525.00") + Decimal("213.39")
    conn.refresh_from_db()
    assert conn.plan == fast
    assert generate_monthly_invoices(DEC) == 0  # the regular December invoice is still unique
    jan, _ = generate_invoice(conn, date(2027, 1, 1))
    assert jan.subtotal == Decimal("800")


def test_downgrade_proposes_credit_note_and_unbilled_month_has_no_prorata(conn):
    generate_invoice(conn, DEC)
    slow = plan("5M", "300")
    staff = User.objects.create_user(username="b", password="x")
    change = change_plan(conn, slow, "cheaper", by=staff, today=DAY_11)
    assert change.invoice is None and change.prorata_amount == Decimal("-142.25")
    adj = change.adjustment
    assert adj.kind == "credit_note" and adj.amount == Decimal("142.25") and adj.approved_at is None
    assert current_balance(conn.customer) == Decimal("525.00")  # nothing until approved

    other = Connection.objects.create(
        customer=conn.customer, plan=slow, pppoe_username="u2", status="pending"
    )
    c2 = change_plan(other, plan("50M", "1500"), "before first bill", today=DAY_11)
    assert c2.prorata_amount == 0 and c2.invoice is None and c2.adjustment is None
    other.refresh_from_db()
    with pytest.raises(PlanChangeError):
        change_plan(other, other.plan, "same", today=DAY_11)
    other.status = "disconnected"
    other.save()
    with pytest.raises(PlanChangeError):
        change_plan(other, slow, "x", today=DAY_11)


def test_plan_change_api_rbac_preview_patch_blocked_and_history(conn):
    generate_invoice(conn, DEC)
    fast = plan("20M", "800")
    billing = User.objects.create_user(username="b", password="x")
    billing.roles.add(Role.objects.get(name="billing"))
    c = APIClient()
    c.force_authenticate(billing)
    base = f"/api/v1/connections/{conn.public_id}"
    r = c.get(f"{base}/plan-quote/?plan={fast.pk}")
    assert r.status_code == 200 and r.json()["billed_this_month"] is True
    assert c.patch(f"{base}/", {"plan": fast.pk}, format="json").status_code == 400
    assert c.post(f"{base}/change-plan/", {"plan": fast.pk}, format="json").status_code == 400
    r = c.post(f"{base}/change-plan/", {"plan": fast.pk, "reason": "upgrade"}, format="json")
    assert r.status_code == 201 and r.json()["to_plan"] == "20M"
    assert Decimal(r.json()["prorata_amount"]) > 0 and r.json()["invoice_no"]
    assert c.post(f"{base}/change-plan/", {"plan": fast.pk, "reason": "again"}).status_code == 409
    assert c.get(f"{base}/plan-changes/").json()[0]["from_plan"] == "10M"
    assert AuditLog.objects.filter(action="change_plan").exists()
    assert Invoice.objects.filter(kind="prorata").count() == 1 and not Adjustment.objects.exists()
    support = User.objects.create_user(username="s", password="x")
    support.roles.add(Role.objects.get(name="support"))
    c.force_authenticate(support)
    assert c.get(f"{base}/plan-quote/?plan={fast.pk}").status_code == 403
