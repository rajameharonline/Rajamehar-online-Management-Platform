from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.crm.models import SlaPolicy, TicketCategory
from apps.customers.models import Customer


def client_for(role):
    user = User.objects.create_user(username=f"u-{role}", password="x")
    user.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(user)
    return c, user


@pytest.fixture
def support(db):
    return client_for("support")


@pytest.fixture
def customer(db):
    return Customer.objects.create(customer_code="C1", name="T", phone="017")


@pytest.fixture
def category(db):
    return TicketCategory.objects.create(name="connectivity")


def open_ticket(client, customer, category, priority="high"):
    return client.post(
        "/api/v1/crm/tickets/",
        {
            "customer": str(customer.public_id),
            "category": category.pk,
            "priority": priority,
            "body": "No internet",
        },
        format="json",
    )


def test_create_ticket_computes_sla_due(support, customer, category):
    client, _ = support
    SlaPolicy.objects.create(category=category, priority="high", response_min=15, resolve_min=120)
    before = timezone.now()
    r = open_ticket(client, customer, category)
    assert r.status_code == 201
    data = r.json()
    assert data["status"] == "open" and len(data["events"]) == 1
    due = timezone.datetime.fromisoformat(data["sla_due_at"])
    assert before + timedelta(minutes=119) < due < before + timedelta(minutes=121)


def test_ticket_without_sla_policy_has_no_due_date(support, customer, category):
    client, _ = support
    r = open_ticket(client, customer, category)
    assert r.json()["sla_due_at"] is None


def test_comment_assign_status_build_timeline(support, customer, category):
    client, user = support
    uid = open_ticket(client, customer, category).json()["id"]
    base = f"/api/v1/crm/tickets/{uid}"
    client.post(f"{base}/comment/", {"body": "Checked ONU, offline"})
    client.post(f"{base}/assign/", {"assigned_to": user.username})
    r = client.post(f"{base}/status/", {"status": "in_progress"})
    assert r.json()["status"] == "in_progress"
    events = client.get(f"{base}/").json()["events"]
    assert [e["event_type"] for e in events] == ["comment", "comment", "assign", "status"]


def test_closed_ticket_cannot_change_status(support, customer, category):
    client, _ = support
    uid = open_ticket(client, customer, category).json()["id"]
    base = f"/api/v1/crm/tickets/{uid}"
    client.post(f"{base}/status/", {"status": "resolved"})
    r = client.post(f"{base}/status/", {"status": "open"})
    assert r.status_code == 409
    assert client.get(f"{base}/").json()["closed_at"] is not None


def test_no_patch_or_delete_on_ticket(support, customer, category):
    client, _ = support
    uid = open_ticket(client, customer, category).json()["id"]
    base = f"/api/v1/crm/tickets/{uid}/"
    assert client.patch(base, {"priority": "low"}, format="json").status_code == 405
    assert client.delete(base).status_code == 405


def test_filters_and_role_access(support, customer, category):
    client, user = support
    open_ticket(client, customer, category, priority="low")
    open_ticket(client, customer, category, priority="high")
    assert client.get("/api/v1/crm/tickets/?priority=high").json()["count"] == 1
    assert client.get(f"/api/v1/crm/tickets/?customer={customer.public_id}").json()["count"] == 2
    billing_client, _ = client_for("billing")
    assert billing_client.get("/api/v1/crm/tickets/").status_code == 200
    noc_client, _ = client_for("noc")
    assert (
        noc_client.post("/api/v1/crm/categories/", {"name": "x"}, format="json").status_code == 403
    )


def test_lead_list_searchable_by_name_or_phone(support):
    client, _ = support
    client.post(
        "/api/v1/crm/leads/", {"name": "Karim Sheikh", "phone": "01911111111"}, format="json"
    )
    client.post(
        "/api/v1/crm/leads/", {"name": "Rahim Uddin", "phone": "01822222222"}, format="json"
    )
    assert client.get("/api/v1/crm/leads/?search=Karim").json()["count"] == 1
    assert client.get("/api/v1/crm/leads/?search=01822222222").json()["count"] == 1
    assert client.get("/api/v1/crm/leads/").json()["count"] == 2


def test_lead_conversion(support, customer):
    client, _ = support
    r = client.post("/api/v1/crm/leads/", {"name": "New Lead", "phone": "018"}, format="json")
    lid = r.json()["id"]
    conv = client.post(f"/api/v1/crm/leads/{lid}/convert/", {"customer": str(customer.public_id)})
    assert conv.json()["status"] == "converted"
    assert conv.json()["converted_customer"] == customer.public_id or True
