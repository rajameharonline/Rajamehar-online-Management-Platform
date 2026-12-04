from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError

from apps.billing.models import Invoice, LedgerEntry
from apps.billing.selectors import current_balance
from apps.billing.services import generate_invoice, generate_monthly_invoices
from apps.connections.models import Connection, ConnectionMac
from apps.connections.services import change_status
from apps.customers.models import Customer
from apps.payments.services import record_payment
from apps.plans.models import Plan, PlanPrice

MONTH = date(2026, 12, 1)


@pytest.fixture
def conn(db):
    cust = Customer.objects.create(customer_code="C1", name="Test", phone="017")
    plan = Plan.objects.create(
        name="10Mbps", download_kbps=10000, upload_kbps=10000, billing_type="postpaid"
    )
    PlanPrice.objects.create(
        plan=plan, price=Decimal("500"), vat_pct=Decimal("5"), effective_from=date(2026, 1, 1)
    )
    return Connection.objects.create(customer=cust, plan=plan, pppoe_username="u1", status="active")


def test_invoice_idempotent_with_vat_and_ledger(conn):
    inv, created = generate_invoice(conn, MONTH)
    again, created2 = generate_invoice(conn, MONTH)
    assert created and not created2 and inv.pk == again.pk
    assert inv.total == Decimal("525.00")
    assert current_balance(conn.customer) == Decimal("525.00")
    assert generate_monthly_invoices(MONTH) == 0


def test_payment_allocates_and_is_idempotent(conn):
    inv, _ = generate_invoice(conn, MONTH)
    record_payment(conn.customer, Decimal("200"), "cash", idempotency_key="k1")
    record_payment(conn.customer, Decimal("200"), "cash", idempotency_key="k1")
    inv.refresh_from_db()
    assert inv.status == Invoice.Status.PARTIAL and inv.paid_amount == Decimal("200")
    record_payment(conn.customer, Decimal("325"), "cash")
    inv.refresh_from_db()
    assert inv.status == Invoice.Status.PAID
    assert current_balance(conn.customer) == Decimal("0")


def test_ledger_is_append_only(conn):
    generate_invoice(conn, MONTH)
    entry = LedgerEntry.objects.first()
    with pytest.raises(PermissionError):
        entry.save()
    with pytest.raises(PermissionError):
        entry.delete()


def test_status_history_and_mac_rules(conn):
    change_status(conn, "suspended", reason="overdue")
    assert conn.history.count() == 1
    ConnectionMac.objects.create(connection=conn, mac="AA-BB-CC-DD-EE-FF")
    assert ConnectionMac.objects.get().mac == "aa:bb:cc:dd:ee:ff"
    with pytest.raises(IntegrityError):
        ConnectionMac.objects.create(connection=conn, mac="aabb.ccdd.eeff")
