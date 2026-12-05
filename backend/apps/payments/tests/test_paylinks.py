from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.billing.models import Invoice
from apps.core.models import AuditLog
from apps.payments.bkash import handle_callback
from apps.payments.models import GatewayTxn, PayLink
from apps.payments.tests.test_bkash import bk, completed, customer  # noqa: F401  (fixture)

CREATE = {"paymentID": "PID1", "bkashURL": "https://bkash/pay"}


def staff(role):
    u = User.objects.create_user(username=f"p-{role}", password="x")
    u.roles.add(Role.objects.get_or_create(name=role)[0])
    c = APIClient()
    c.force_authenticate(u)
    return c


def make_link(customer):  # noqa: F811
    inv = Invoice.objects.get(customer=customer)
    r = staff("billing").post("/api/v1/payments/pay-links/", {"invoice": str(inv.public_id)})
    assert r.status_code == 201
    token = r.json()["url"].rsplit("/", 1)[1]
    return inv, r.json(), token


def test_link_flow_pays_invoice_via_verified_bkash(customer):  # noqa: F811
    inv, link, token = make_link(customer)
    assert link["url"].startswith("http://localhost:5173/pay/") and len(token) == 22
    assert not PayLink.objects.filter(token_hash=token).exists()  # only the hash is stored

    public = APIClient()
    view = public.get(f"/api/v1/payments/public/pay/{token}/").json()
    assert view["invoice_no"] == inv.invoice_no and view["amount_due"] == str(inv.total)
    assert "phone" not in view

    with bk(create_payment=CREATE) as m:
        r = public.post(f"/api/v1/payments/public/pay/{token}/bkash/")
        assert r.status_code == 201 and r.json()["bkash_url"] == "https://bkash/pay"
        # double click: same in-flight checkout reused, bKash not called again
        assert public.post(f"/api/v1/payments/public/pay/{token}/bkash/").status_code == 201
        assert m.return_value.create_payment.call_count == 1
        assert m.return_value.create_payment.call_args.args[0] == f"{inv.total:.2f}"
    txn = GatewayTxn.objects.get()
    assert txn.payment.received_by is None

    with bk(execute_payment=completed(txn, amount=f"{inv.total:.2f}")):
        handle_callback("PID1", "success")
    inv.refresh_from_db()
    assert inv.status == "paid"
    after = public.get(f"/api/v1/payments/public/pay/{token}/").json()
    assert after["amount_due"] == "0.00"
    assert public.post(f"/api/v1/payments/public/pay/{token}/bkash/").status_code == 409
    assert AuditLog.objects.filter(entity="pay_link", action="create").exists()


def test_bad_expired_revoked_tokens(customer):  # noqa: F811
    _, link, token = make_link(customer)
    public = APIClient()
    assert public.get("/api/v1/payments/public/pay/not-a-real-token/").status_code == 404

    PayLink.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert public.get(f"/api/v1/payments/public/pay/{token}/").status_code == 410

    PayLink.objects.update(expires_at=timezone.now() + timedelta(days=1))
    assert (
        staff("support").post(f"/api/v1/payments/pay-links/{link['id']}/revoke/").status_code == 403
    )
    r = staff("admin").post(f"/api/v1/payments/pay-links/{link['id']}/revoke/")
    assert r.status_code == 200 and r.json()["state"] == "revoked"
    assert public.post(f"/api/v1/payments/public/pay/{token}/bkash/").status_code == 410


def test_staff_list_rbac_and_paid_invoice_refused(customer):  # noqa: F811
    inv, _, _ = make_link(customer)
    sup = staff("support")
    rows = sup.get(f"/api/v1/payments/pay-links/?invoice={inv.public_id}").json()
    assert len(rows) == 1 and "url" not in rows[0] and rows[0]["state"] == "active"
    assert staff("noc").get("/api/v1/payments/pay-links/").status_code == 403
    Invoice.objects.filter(pk=inv.pk).update(status="paid")
    r = sup.post("/api/v1/payments/pay-links/", {"invoice": str(inv.public_id)})
    assert r.status_code == 409
