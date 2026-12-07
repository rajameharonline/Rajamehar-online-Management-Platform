from datetime import date
from decimal import Decimal

from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.services import generate_invoice
from apps.connections.models import Connection
from apps.connections.services import suspend_overdue
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.notifications.customer import send_due_reminders
from apps.notifications.models import Message
from apps.payments.services import record_payment
from apps.plans.models import Plan, PlanPrice


def staff(role):
    u = User.objects.create_user(username=f"n-{role}", password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return c


def setup_conn(email="rahim@example.com"):
    plan = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1)
    PlanPrice.objects.create(
        plan=plan, price=Decimal("500"), vat_pct=0, effective_from=date(2026, 1, 1)
    )
    cust = Customer.objects.create(customer_code="C1", name="রহিম", phone="017", email=email)
    return Connection.objects.create(
        customer=cust, plan=plan, pppoe_username="rahim", status="active"
    )


def test_invoice_payment_reminder_suspension_notices_once_each(
    db, django_capture_on_commit_callbacks, settings
):
    settings.COMPANY = {**settings.COMPANY, "name": "ISP", "phone": "09600"}
    conn = setup_conn()
    with django_capture_on_commit_callbacks(execute=True):
        invoice, _ = generate_invoice(conn, date(2026, 12, 1))
        generate_invoice(conn, date(2026, 12, 1))  # re-run of the job: no second notice
    msg = Message.objects.get(template_code="invoice_issued")
    assert msg.status == "sent" and msg.to_addr == "rahim@example.com"
    assert "৳500.00" in msg.body and invoice.invoice_no in msg.subject
    assert len(mail.outbox) == 1

    # reminder: due 2026-12-11, window = 3 days before; twice on the same/next day = once
    with django_capture_on_commit_callbacks(execute=True):
        assert send_due_reminders(date(2026, 12, 7)) == 0  # too early
        assert send_due_reminders(date(2026, 12, 8)) == 1
        assert send_due_reminders(date(2026, 12, 9)) == 0
    # overdue suspension
    with django_capture_on_commit_callbacks(execute=True):
        assert suspend_overdue(date(2026, 12, 30)) == 1
    sus = Message.objects.get(template_code="suspended")
    assert "rahim" in sus.body and "৳500.00" in sus.body

    with django_capture_on_commit_callbacks(execute=True):
        record_payment(conn.customer, Decimal("500"), "cash")
    paid = Message.objects.get(template_code="payment_received")
    assert "ক্যাশ" in paid.body and "অবশিষ্ট বকেয়া ৳0.00" in paid.body
    assert list(Message.objects.values_list("template_code", flat=True).order_by("id")) == [
        "invoice_issued",
        "due_reminder",
        "suspended",
        "payment_received",
    ]


def test_no_address_or_disabled_event_sends_nothing(db, settings):
    conn = setup_conn(email="")
    generate_invoice(conn, date(2026, 12, 1))
    assert not Message.objects.exists()
    settings.CUSTOMER_NOTIFY_EVENTS = ["payment_received"]
    conn.customer.email = "a@b.io"
    conn.customer.save()
    generate_invoice(conn, date(2027, 1, 1))
    assert not Message.objects.exists()


def test_message_log_resend_and_retry_api(db, django_capture_on_commit_callbacks, settings):
    conn = setup_conn()
    invoice, _ = generate_invoice(conn, date(2026, 12, 1))
    billing = staff("billing")
    with django_capture_on_commit_callbacks(execute=True):
        r = billing.post(f"/api/v1/billing/invoices/{invoice.public_id}/notify/")
    assert r.status_code == 200 and r.data == {"queued": 1}
    assert AuditLog.objects.filter(entity="invoice", action="notify").exists()
    assert (
        staff("support").post(f"/api/v1/billing/invoices/{invoice.public_id}/notify/").status_code
        == 403
    )

    r = billing.get(f"/api/v1/notifications/messages/?customer={conn.customer.public_id}")
    assert r.status_code == 200 and r.data["count"] == 2 and "body" not in r.data["results"][0]

    failed = Message.objects.filter(status="queued").first()
    Message.objects.filter(pk=failed.pk).update(status="failed", error="smtp down")
    assert billing.post(f"/api/v1/notifications/messages/{failed.pk}/retry/").status_code == 403
    admin = staff("admin")
    with django_capture_on_commit_callbacks(execute=True):
        r = admin.post(f"/api/v1/notifications/messages/{failed.pk}/retry/")
    assert r.status_code == 200
    failed.refresh_from_db()
    assert failed.status == "sent" and failed.attempts == 1
    assert admin.post(f"/api/v1/notifications/messages/{failed.pk}/retry/").status_code == 409
    assert staff("noc").get("/api/v1/notifications/messages/").status_code == 403

    conn.customer.email = ""
    conn.customer.save()
    assert billing.post(f"/api/v1/billing/invoices/{invoice.public_id}/notify/").status_code == 409
