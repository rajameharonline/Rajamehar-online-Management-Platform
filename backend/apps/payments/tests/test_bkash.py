from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.billing.services import generate_invoice
from apps.connections.models import Connection
from apps.customers.models import Customer
from apps.payments.bkash import handle_callback, resolve, start_checkout
from apps.payments.models import GatewayTxn, Payment
from apps.payments.tasks import expire_stale_pending_payments, verify_pending_bkash
from apps.plans.models import Plan, PlanPrice
from integrations.bkash.client import BkashError, BkashTimeout

CLIENT = "apps.payments.bkash.BkashClient"


@pytest.fixture
def customer(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    conn = Connection.objects.create(customer=cust, plan=plan, pppoe_username="u", status="active")
    generate_invoice(conn, date(2026, 12, 1))
    return cust


def bk(**methods):
    client = mock.Mock()
    for name, value in methods.items():
        getattr(client, name).side_effect = value if isinstance(value, Exception) else None
        if not isinstance(value, Exception):
            getattr(client, name).return_value = value
    return mock.patch(CLIENT, return_value=client)


def completed(txn, amount="500.00", **extra):
    return {
        "transactionStatus": "Completed",
        "trxID": "TRX1",
        "amount": amount,
        "merchantInvoiceNumber": txn.merchant_invoice_no,
        "statusCode": "0000",
        **extra,
    }


def checkout(customer, key="k1"):
    with bk(create_payment={"paymentID": "PID1", "bkashURL": "https://bkash/pay"}):
        return start_checkout(customer, Decimal("500"), key)


def test_create_is_idempotent(customer):
    txn = checkout(customer)
    assert checkout(customer).pk == txn.pk
    assert txn.bkash_payment_id == "PID1" and txn.payment.status == "pending"


def test_success_callback_executes_and_settles(customer):
    txn = checkout(customer)
    with bk(execute_payment=completed(txn)) as m:
        handle_callback("PID1", "success")
        handle_callback("PID1", "success")  # replay: execute must not run twice
        assert m.return_value.execute_payment.call_count == 1
    txn.refresh_from_db()
    assert txn.status == "completed" and txn.trx_id == "TRX1"
    assert txn.payment.status == "success" and Invoice.objects.get().status == "paid"


def test_callback_status_is_not_trusted_on_amount_mismatch(customer):
    txn = checkout(customer)
    with bk(execute_payment=completed(txn, amount="5.00")):
        handle_callback("PID1", "success")
    txn.refresh_from_db()
    assert txn.status == "failed" and txn.payment.status == "failed"
    assert Invoice.objects.get().status == "issued"


@pytest.mark.parametrize("status,expected", [("cancel", "cancelled"), ("failure", "failed")])
def test_cancel_and_failure_never_execute(customer, status, expected):
    checkout(customer)
    with bk() as m:
        txn = handle_callback("PID1", status)
        assert not m.return_value.execute_payment.called
    assert txn.status == expected and txn.payment.status == "failed"


def test_execute_timeout_resolved_by_query_job(customer):
    txn = checkout(customer)
    with bk(execute_payment=BkashTimeout("t"), query_payment=BkashTimeout("t")):
        handle_callback("PID1", "success")
    txn.refresh_from_db()
    assert txn.status == "unknown" and txn.payment.status == "pending"
    with bk(query_payment=completed(txn)):
        assert verify_pending_bkash() == 1
    txn.refresh_from_db()
    assert txn.status == "completed" and txn.payment.status == "success"


def test_late_completion_after_failure_still_settles(customer):
    """Money taken by bKash must never be lost even if we had given up."""
    txn = checkout(customer)
    Payment.objects.filter(pk=txn.payment_id).update(status="failed")
    GatewayTxn.objects.filter(pk=txn.pk).update(status="unknown")
    txn.refresh_from_db()
    with bk(query_payment=completed(txn)):
        resolve(txn)
    txn.payment.refresh_from_db()
    assert txn.payment.status == "success"


def test_execute_error_fails(customer):
    checkout(customer)
    with bk(execute_payment=BkashError("2056: Invalid Payment State")):
        txn = handle_callback("PID1", "success")
    assert txn.status == "failed"


def test_abandoned_closed_after_24h_and_generic_expiry_skips_bkash(customer):
    txn = checkout(customer)
    GatewayTxn.objects.filter(pk=txn.pk).update(created_at=timezone.now() - timedelta(hours=25))
    Payment.objects.filter(pk=txn.payment_id).update(
        created_at=timezone.now() - timedelta(hours=25)
    )
    assert expire_stale_pending_payments() == 0  # bKash handled by the query job
    with bk(query_payment={"transactionStatus": "Initiated", "statusCode": "0000"}):
        verify_pending_bkash()
    txn.refresh_from_db()
    assert txn.status == "failed"


def test_api_create_and_callback_redirect(customer, settings):
    settings.BKASH_RESULT_URL = "https://app/result"
    user = User.objects.create_user(username="b", password="x")
    user.roles.add(Role.objects.get(name="billing"))
    c = APIClient()
    c.force_authenticate(user)
    body = {"customer": str(customer.public_id), "amount": "500"}
    assert c.post("/api/v1/payments/bkash/create/", body, format="json").status_code == 400
    with bk(create_payment={"paymentID": "PID1", "bkashURL": "https://bkash/pay"}):
        r = c.post(
            "/api/v1/payments/bkash/create/", body, format="json", headers={"Idempotency-Key": "x"}
        )
    assert r.status_code == 201 and r.json()["bkash_url"] == "https://bkash/pay"
    txn = GatewayTxn.objects.get()
    anon = APIClient()
    with bk(execute_payment=completed(txn)):
        r = anon.get("/api/v1/payments/bkash/callback/?paymentID=PID1&status=success")
    assert r.status_code == 302 and r["Location"].startswith("https://app/result?status=success")
    assert anon.get("/api/v1/payments/bkash/callback/?paymentID=nope&status=success")[
        "Location"
    ].endswith("status=unknown")


def test_create_unavailable_returns_502(customer):
    user = User.objects.create_user(username="b", password="x")
    user.roles.add(Role.objects.get(name="billing"))
    c = APIClient()
    c.force_authenticate(user)
    with bk(create_payment=BkashTimeout("t")):
        r = c.post(
            "/api/v1/payments/bkash/create/",
            {"customer": str(customer.public_id), "amount": "500"},
            format="json",
            headers={"Idempotency-Key": "y"},
        )
    assert r.status_code == 502
