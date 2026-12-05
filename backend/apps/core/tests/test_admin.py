"""Admin change pages render (regression: ReadOnlyAdminMixin on inlines once 500'd them)."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.billing.services import generate_invoice
from apps.connections.models import Connection
from apps.crm.models import TicketCategory
from apps.crm.services import create_ticket
from apps.customers.models import Customer
from apps.monitoring.models import Incident
from apps.monitoring.olt import apply_readings
from apps.network.models import Device
from apps.plans.models import Plan, PlanPrice
from integrations.olt import OnuReading


@pytest.mark.django_db
def test_admin_list_and_change_pages_with_inlines(client):
    customer = Customer.objects.create(customer_code="C1", name="X", phone="017")
    plan = Plan.objects.create(name="P", upload_kbps=1, download_kbps=1)
    PlanPrice.objects.create(plan=plan, price=Decimal("500"), effective_from=date(2026, 1, 1))
    conn = Connection.objects.create(
        customer=customer, plan=plan, pppoe_username="u1", status="active"
    )
    invoice, _ = generate_invoice(conn, date(2026, 12, 1))
    ticket = create_ticket(customer, TicketCategory.objects.create(name="T"), "low", body="hi")
    olt = Device.objects.create(type="olt", name="O", mgmt_ip="10.3.0.1")
    apply_readings(olt, [OnuReading(1, i, f"S{i}", "online") for i in range(5)])
    apply_readings(olt, [OnuReading(1, i, f"S{i}", "offline") for i in range(5)])
    incident = Incident.objects.get()

    client.force_login(get_user_model().objects.create_superuser("a", "a@x.com", "p"))
    for url in [
        f"/admin/billing/invoice/{invoice.pk}/change/",
        f"/admin/connections/connection/{conn.pk}/change/",
        f"/admin/crm/ticket/{ticket.pk}/change/",
        f"/admin/plans/plan/{plan.pk}/change/",
        f"/admin/monitoring/incident/{incident.pk}/change/",
        "/admin/monitoring/incident/",
        "/admin/network/onu/",
        "/admin/network/oltport/",
        "/admin/monitoring/onusignallog/",
    ]:
        assert client.get(url).status_code == 200, url
