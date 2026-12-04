from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.billing.services import generate_invoice
from apps.connections.models import Connection
from apps.connections.services import AUTO_SUSPEND_REASON, change_status, suspend_overdue
from apps.connections.tasks import resync_failed_connections
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.payments.services import record_payment
from apps.plans.models import Plan, PlanPrice
from integrations import fake


@pytest.fixture(autouse=True)
def reset_fake():
    fake.STATE.clear()
    fake.FAIL_NEXT.clear()


@pytest.fixture
def conn(db, django_capture_on_commit_callbacks):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    plan = Plan.objects.create(
        name="20M", download_kbps=20000, upload_kbps=10000, billing_type="postpaid"
    )
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    c = Connection(customer=cust, plan=plan, pppoe_username="user1")
    c.set_pppoe_password("s3cret!")
    c.save()
    with django_capture_on_commit_callbacks(execute=True):
        change_status(c, "active", "installed")
    return c


def test_activation_pushes_state_and_audits(conn):
    st = fake.STATE["user1"]
    assert st.enabled and st.password == "s3cret!" and st.rate_limit == "10000k/20000k"
    conn.refresh_from_db()
    assert conn.sync_status == "synced" and conn.password_ref != "s3cret!"
    assert AuditLog.objects.filter(action="device_sync", result="ok").exists()


def test_overdue_suspend_then_payment_restores(conn, django_capture_on_commit_callbacks):
    inv, _ = generate_invoice(conn, date(2026, 11, 1))
    with django_capture_on_commit_callbacks(execute=True):
        assert suspend_overdue(inv.due_date) == 0  # due today: not yet overdue
        assert suspend_overdue(inv.due_date + timedelta(days=1)) == 1
    conn.refresh_from_db()
    assert conn.status == "suspended" and not fake.STATE["user1"].enabled

    with django_capture_on_commit_callbacks(execute=True):
        record_payment(conn.customer, Decimal("200"), "cash")  # partial: stays suspended
    conn.refresh_from_db()
    assert conn.status == "suspended"
    with django_capture_on_commit_callbacks(execute=True):
        record_payment(conn.customer, Decimal("300"), "cash")
    conn.refresh_from_db()
    assert conn.status == "active" and fake.STATE["user1"].enabled


def test_manual_suspension_is_not_auto_restored(conn, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        change_status(conn, "suspended", "abuse")
        record_payment(conn.customer, Decimal("100"), "cash")
    conn.refresh_from_db()
    assert conn.status == "suspended"
    assert conn.history.order_by("-id").first().reason != AUTO_SUSPEND_REASON


def test_device_failure_marks_failed_and_resync_recovers(conn, django_capture_on_commit_callbacks):
    fake.FAIL_NEXT.extend([True] * 10)  # fail every retry
    with django_capture_on_commit_callbacks(execute=True):
        change_status(conn, "suspended", "x")
    conn.refresh_from_db()
    assert conn.sync_status == "failed" and "fake timeout" in conn.sync_error
    assert fake.STATE["user1"].enabled  # device still has old state; DB knows it's not synced

    fake.FAIL_NEXT.clear()
    Connection.objects.filter(pk=conn.pk).update(updated_at=timezone.now() - timedelta(minutes=10))
    assert resync_failed_connections() == 1
    conn.refresh_from_db()
    assert conn.sync_status == "synced" and not fake.STATE["user1"].enabled


def test_disconnect_removes_subscriber(conn, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        change_status(conn, "disconnected", "left")
    assert "user1" not in fake.STATE


def test_encrypted_password_fits_column(conn):
    conn.set_pppoe_password("x" * 64)
    assert len(conn.password_ref) > 100  # must be TextField, not CharField(100)
    assert conn.pppoe_password == "x" * 64
