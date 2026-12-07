from datetime import date, datetime
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.billing.cycles import cycle_for, first_billing_day
from apps.billing.models import Invoice
from apps.billing.prorata import quote
from apps.billing.services import generate_due_invoices
from apps.connections.models import Connection
from apps.connections.services import change_status
from apps.customers.models import Customer
from apps.plans.models import Plan, PlanPrice


def at(*a):
    return timezone.make_aware(datetime(*a), timezone.get_current_timezone())


def test_cycle_math():
    c = cycle_for(15, date(2026, 12, 20))
    assert (c.start, c.end, c.key, c.days) == (
        date(2026, 12, 15),
        date(2027, 1, 14),
        date(2026, 12, 1),
        31,
    )
    c = cycle_for(15, date(2027, 1, 3))  # before the billing day: last month's cycle
    assert (c.start, c.key) == (date(2026, 12, 15), date(2026, 12, 1))
    assert cycle_for(1, date(2027, 2, 9)).end == date(2027, 2, 28)
    assert first_billing_day(date(2026, 12, 7)) == 7 and first_billing_day(date(2026, 12, 30)) == 1


@pytest.fixture
def plan(db):
    p = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(
        plan=p, price=Decimal("600"), vat_pct=0, effective_from=date(2026, 1, 1)
    )
    return p


def test_activation_cycle_daily_job_catch_up_and_no_part_cycle_charge(plan, settings):
    settings.BILLING_CYCLE = "activation"
    cust = Customer.objects.create(customer_code="C1", name="T", phone="1")
    conn = Connection.objects.create(customer=cust, plan=plan, pppoe_username="a")
    change_status(conn, "active", "installed")
    conn.refresh_from_db()
    day = timezone.localdate(conn.activated_at).day
    assert conn.billing_day == (day if day <= 28 else 1)

    conn.billing_day, conn.activated_at = 15, at(2026, 12, 15, 10)
    conn.save()
    Invoice.objects.filter(connection=conn).delete()
    late = Connection.objects.create(  # activated after its cycle began: waits for the next one
        customer=cust,
        plan=plan,
        pppoe_username="b",
        status="active",
        billing_day=1,
        activated_at=at(2026, 12, 5),
    )
    assert generate_due_invoices(date(2026, 12, 14)) == 0  # Nov 15 cycle: before activation
    assert generate_due_invoices(date(2026, 12, 15)) == 1
    inv = Invoice.objects.get(connection=conn, period_month=date(2026, 12, 1))
    assert (inv.period_start, inv.period_end, inv.due_date) == (
        date(2026, 12, 15),
        date(2027, 1, 14),
        date(2026, 12, 25),
    )
    assert "2026-12-15 - 2027-01-14" in inv.lines.get().description
    assert generate_due_invoices(date(2026, 12, 20)) == 0  # idempotent, late still waits
    assert not Invoice.objects.filter(connection=late).exists()
    assert generate_due_invoices(date(2027, 1, 3)) == 1  # missed the 1st: caught up for late
    assert Invoice.objects.get(connection=late).period_start == date(2027, 1, 1)

    # pro-rata follows the connection's own cycle (Dec 15 - Jan 14), not the calendar month
    q = quote(conn, plan, date(2026, 12, 30))
    assert (q["days_remaining"], q["days_in_month"]) == (16, 31) and q["regular_invoice"] == inv
