import json

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer
from apps.plans.models import Plan

URL = "/api/v1/network/devices/"


def client_for(role):
    user = User.objects.create_user(username=f"u-{role}", password="x")
    user.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def admin(db):
    return client_for("admin")


def make_device(c, **extra):
    cred = c.post("/api/v1/network/credentials/", {"vault_key": "NAS1", "kind": "api"}).json()
    body = {
        "type": "mikrotik",
        "name": "NAS-1",
        "mgmt_ip": "192.0.2.1",
        "credential": cred["id"],
        **extra,
    }
    return c.post(URL, body, format="json")


def test_device_crud_audit_and_filters(admin):
    r = make_device(admin)
    assert r.status_code == 201
    uid = r.json()["id"]
    assert AuditLog.objects.filter(entity="device", action="create").exists()
    assert admin.get(f"{URL}?type=mikrotik").json()["count"] == 1
    assert admin.get(f"{URL}?search=192.0.2.1").json()["count"] == 1
    assert admin.get(f"{URL}?search=nas").json()["count"] == 1
    assert admin.patch(f"{URL}{uid}/", {"firmware": "7.14"}, format="json").status_code == 200
    assert admin.delete(f"{URL}{uid}/").status_code == 204
    assert admin.get(URL).json()["count"] == 0


def test_credential_kind_validation_and_vault_key_normalised(admin):
    rad = admin.post("/api/v1/network/credentials/", {"vault_key": "NAS1_RAD", "kind": "radius"})
    assert rad.json()["vault_key"] == "nas1_rad"
    r = admin.post(
        URL,
        {"type": "mikrotik", "name": "N", "mgmt_ip": "192.0.2.9", "credential": rad.json()["id"]},
        format="json",
    )
    assert r.status_code == 400
    bad = admin.post("/api/v1/network/credentials/", {"vault_key": "a-b;", "kind": "api"})
    assert bad.status_code == 400
    assert admin.delete(f"/api/v1/network/credentials/{rad.json()['id']}/").status_code == 405


def test_role_access(admin):
    uid = make_device(admin).json()["id"]
    support = client_for("support")
    assert support.get(URL).status_code == 200
    assert support.patch(f"{URL}{uid}/", {"name": "x"}, format="json").status_code == 403
    assert client_for("noc").patch(f"{URL}{uid}/", {"name": "x"}, format="json").status_code == 200
    assert client_for("billing").get(URL).status_code == 403
    assert support.get("/api/v1/network/credentials/").status_code == 403


def test_cannot_delete_device_with_connections(admin):
    uid = make_device(admin).json()["id"]
    from apps.network.models import Device

    cust = Customer.objects.create(customer_code="C", name="T", phone="1")
    plan = Plan.objects.create(name="P", download_kbps=1, upload_kbps=1, billing_type="postpaid")
    Connection.objects.create(customer=cust, plan=plan, nas=Device.objects.get(public_id=uid))
    assert admin.delete(f"{URL}{uid}/").status_code == 400


def test_credential_check_never_reveals_secret(admin, monkeypatch):
    uid = make_device(admin).json()["id"]
    assert admin.get(f"{URL}{uid}/credential_check/").json() == {
        "credential": "missing_in_vault",
        "radius_credential": "not_set",
    }
    monkeypatch.setenv("VAULT_NAS1", json.dumps({"username": "api", "password": "TOPSECRET"}))
    r = admin.get(f"{URL}{uid}/credential_check/")
    assert r.json()["credential"] == "ok" and "TOPSECRET" not in r.content.decode()
