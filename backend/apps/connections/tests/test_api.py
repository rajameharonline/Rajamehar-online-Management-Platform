import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.customers.models import Customer
from apps.plans.models import Plan


def client_for(role):
    user = User.objects.create_user(username=f"u-{role}", password="x")
    user.roles.add(Role.objects.get(name=role))  # roles come from the seed migration
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def setup(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    plan = Plan.objects.create(name="X", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    return cust, plan


def create(c, cust, plan, user="u1"):
    return c.post(
        "/api/v1/connections/",
        {"customer": str(cust.public_id), "plan": plan.pk, "pppoe_username": user},
        format="json",
    )


def test_roles_seeded(db):
    assert set(Role.objects.values_list("name", flat=True)) == {
        "admin",
        "billing",
        "support",
        "technician",
        "noc",
    }


def test_lifecycle_and_history(setup):
    cust, plan = setup
    c = client_for("admin")
    r = create(c, cust, plan)
    assert r.status_code == 201 and r.json()["status"] == "pending"
    cid = r.json()["id"]
    base = f"/api/v1/connections/{cid}"
    assert c.post(f"{base}/suspend/", {"reason": "x"}).status_code == 409  # pending can't suspend
    assert c.post(f"{base}/activate/", {}).status_code == 400  # reason required
    assert c.post(f"{base}/activate/", {"reason": "installed"}).json()["status"] == "active"
    assert c.post(f"{base}/suspend/", {"reason": "overdue"}).json()["status"] == "suspended"
    assert c.post(f"{base}/activate/", {"reason": "paid"}).json()["status"] == "active"
    assert c.post(f"{base}/disconnect/", {"reason": "left"}).json()["status"] == "disconnected"
    from apps.connections.models import Connection

    assert Connection.objects.get().history.count() == 4


def test_status_not_writable_directly_and_no_delete(setup):
    cust, plan = setup
    c = client_for("admin")
    cid = create(c, cust, plan).json()["id"]
    r = c.patch(f"/api/v1/connections/{cid}/", {"status": "active"}, format="json")
    assert r.json()["status"] == "pending"
    assert c.delete(f"/api/v1/connections/{cid}/").status_code == 405


def test_mac_normalised_and_unique_active(setup):
    cust, plan = setup
    c = client_for("noc")
    a = create(c, cust, plan, "u1").json()["id"]
    b = create(c, cust, plan, "u2").json()["id"]
    r = c.post(f"/api/v1/connections/{a}/macs/", {"mac": "AA-BB-CC-DD-EE-FF"}, format="json")
    assert r.status_code == 201 and r.json()["mac"] == "aa:bb:cc:dd:ee:ff"
    assert (
        c.post(
            f"/api/v1/connections/{b}/macs/", {"mac": "aabb.ccdd.eeff"}, format="json"
        ).status_code
        == 409
    )
    assert c.post(f"/api/v1/connections/{a}/macs/", {"mac": "zz"}, format="json").status_code == 400


def test_api_exposes_nas_password_and_sync_fields(setup):
    """Regression: the serializer must carry nas/pppoe_password/sync_* (views.py assumes them)."""
    cust, plan = setup
    c = client_for("admin")
    from apps.network.models import CredentialRef, Device

    cred = CredentialRef.objects.create(vault_key="nasX", kind="api")
    nas = Device.objects.create(
        type="mikrotik", name="NAS-X", mgmt_ip="192.0.2.50", credential=cred
    )
    r = create(c, cust, plan, "pwtest")
    uid = r.json()["id"]
    assert r.json()["sync_status"] == "pending"
    assert "pppoe_password" not in r.json()  # write-only, never echoed back

    patched = c.patch(
        f"/api/v1/connections/{uid}/", {"nas": nas.pk, "pppoe_password": "s3cret!"}, format="json"
    )
    assert patched.status_code == 200 and patched.json()["nas"] == nas.pk

    from apps.connections.models import Connection

    conn = Connection.objects.get(public_id=uid)
    assert conn.nas_id == nas.pk
    assert conn.pppoe_password == "s3cret!"
    assert len(conn.password_ref) >= 100  # Fernet ciphertext, never the plain password


def test_terminate_only_disconnected_without_dues_releases_mac_and_onu(setup):
    from datetime import date

    from apps.billing.models import Invoice
    from apps.connections.models import Connection, ConnectionMac
    from apps.core.models import AuditLog
    from apps.network.models import Onu

    cust, plan = setup
    admin = client_for("admin")
    cid = create(admin, cust, plan, "t1").json()["id"]
    base = f"/api/v1/connections/{cid}"
    admin.post(f"{base}/macs/", {"mac": "aa:bb:cc:00:00:01"}, format="json")
    conn = Connection.objects.get(public_id=cid)
    Onu.objects.create(serial="S1", connection=conn)
    admin.post(f"{base}/activate/", {"reason": "x"})
    assert (
        admin.post(f"{base}/terminate/", {"reason": "left"}).status_code == 409
    )  # not disconnected
    admin.post(f"{base}/disconnect/", {"reason": "left"})
    inv = Invoice.objects.create(
        invoice_no="I1",
        customer=cust,
        connection=conn,
        period_month=date(2026, 12, 1),
        subtotal=100,
        total=100,
        due_date=date(2026, 12, 10),
        status="issued",
    )
    r = admin.post(f"{base}/terminate/", {"reason": "left"})
    assert r.status_code == 409 and "unpaid" in r.json()["detail"]
    Invoice.objects.filter(pk=inv.pk).update(status="paid")
    assert client_for("billing").post(f"{base}/terminate/", {"reason": "x"}).status_code == 403
    assert admin.post(f"{base}/terminate/", {}).status_code == 400  # reason required
    r = admin.post(f"{base}/terminate/", {"reason": "left the area"})
    assert r.status_code == 200 and r.json()["status"] == "terminated"
    assert not ConnectionMac.objects.filter(is_active=True).exists()
    assert Onu.objects.get().connection is None
    assert AuditLog.objects.filter(action="terminate").exists()
    # final state: nothing reopens it and the freed MAC can go to another connection
    assert admin.post(f"{base}/activate/", {"reason": "x"}).status_code == 409
    assert (
        admin.post(f"{base}/macs/", {"mac": "aa:bb:cc:00:00:02"}, format="json").status_code == 409
    )
    other = create(admin, cust, plan, "t2").json()["id"]
    r = admin.post(
        f"/api/v1/connections/{other}/macs/", {"mac": "aa:bb:cc:00:00:01"}, format="json"
    )
    assert r.status_code == 201
