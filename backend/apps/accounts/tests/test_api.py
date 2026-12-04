import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.core.models import AuditLog

STRONG = "Kx9!pq7Zr2"


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(username="boss", password=STRONG)
    user.roles.add(Role.objects.get(name="admin"))
    return user


@pytest.fixture
def admin(admin_user):
    c = APIClient()
    c.force_authenticate(admin_user)
    return c


def test_jwt_login_and_me(admin_user):
    c = APIClient()
    assert c.post("/api/v1/auth/token/", {"username": "boss", "password": "bad"}).status_code == 401
    tok = c.post("/api/v1/auth/token/", {"username": "boss", "password": STRONG}).json()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tok['access']}")
    me = c.get("/api/v1/accounts/me/").json()
    assert me["username"] == "boss" and me["roles"] == ["admin"]
    assert "password" not in me


def test_create_staff_with_roles_and_password_policy(admin):
    weak = admin.post(
        "/api/v1/accounts/staff/",
        {"username": "a", "password": "123", "roles": ["billing"]},
        format="json",
    )
    assert weak.status_code == 400
    r = admin.post(
        "/api/v1/accounts/staff/",
        {"username": "a", "password": STRONG, "roles": ["billing", "support"]},
        format="json",
    )
    assert r.status_code == 201 and sorted(r.json()["roles"]) == ["billing", "support"]
    assert "password" not in r.json()
    assert User.objects.get(username="a").check_password(STRONG)
    assert AuditLog.objects.filter(entity="staff", action="create").exists()
    assert (
        admin.post(
            "/api/v1/accounts/staff/", {"username": "b", "roles": []}, format="json"
        ).status_code
        == 400
    )  # password required


def test_update_roles_set_password_and_no_delete(admin):
    uid = admin.post(
        "/api/v1/accounts/staff/",
        {"username": "a", "password": STRONG, "roles": ["billing"]},
        format="json",
    ).json()["id"]
    r = admin.patch(
        f"/api/v1/accounts/staff/{uid}/", {"roles": ["noc"], "is_active": False}, format="json"
    )
    assert r.json()["roles"] == ["noc"] and r.json()["is_active"] is False
    assert (
        admin.patch(
            f"/api/v1/accounts/staff/{uid}/", {"password": STRONG}, format="json"
        ).status_code
        == 400
    )
    assert (
        admin.post(
            f"/api/v1/accounts/staff/{uid}/set_password/", {"password": "Nw8#lm3Qz5"}
        ).status_code
        == 204
    )
    assert User.objects.get(pk=uid).check_password("Nw8#lm3Qz5")
    assert admin.delete(f"/api/v1/accounts/staff/{uid}/").status_code == 405


def test_self_protection(admin, admin_user):
    url = f"/api/v1/accounts/staff/{admin_user.pk}/"
    assert admin.patch(url, {"is_active": False}, format="json").status_code == 400
    assert admin.patch(url, {"roles": ["billing"]}, format="json").status_code == 400


def test_admin_cannot_see_superuser_and_non_admin_denied(admin, db):
    su = User.objects.create_superuser(username="root", password=STRONG)
    assert admin.get(f"/api/v1/accounts/staff/{su.pk}/").status_code == 404
    assert "is_superuser" not in admin.get("/api/v1/accounts/staff/").json()["results"][0]
    other = User.objects.create_user(username="s", password=STRONG)
    other.roles.add(Role.objects.get(name="support"))
    c = APIClient()
    c.force_authenticate(other)
    assert c.get("/api/v1/accounts/staff/").status_code == 403
    assert c.get("/api/v1/accounts/me/").status_code == 200
    assert len(admin.get("/api/v1/accounts/roles/").json()["results"]) == 4
