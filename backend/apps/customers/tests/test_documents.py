from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.core.models import AuditLog
from apps.crm.models import Ticket, TicketCategory, TicketEvent
from apps.customers.models import Customer, CustomerDocument

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.4\n%test\n"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    settings.UPLOAD_MAX_BYTES = 1024


def staff(role):
    u = User.objects.create_user(username=f"d-{role}", password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return c


def f(name, data, ctype="application/octet-stream"):
    return SimpleUploadedFile(name, data, content_type=ctype)


def test_customer_document_upload_validation_download_and_soft_delete(db, tmp_path):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    sup = staff("support")
    url = "/api/v1/customers/documents/"
    body = {"customer": str(cust.public_id), "kind": "nid"}
    # content decides, not the name or the declared type
    fake = f("nid.png", b"<html><script>x</script>", "image/png")
    assert sup.post(url, {**body, "file": fake}, format="multipart").status_code == 400
    big = f("big.pdf", PDF + b"0" * 2048)
    assert sup.post(url, {**body, "file": big}, format="multipart").status_code == 400
    r = sup.post(url, {**body, "file": f("../../etc/নথি.png", PNG)}, format="multipart")
    assert r.status_code == 201
    doc = CustomerDocument.objects.get()
    assert doc.content_type == "image/png" and doc.original_name == "নথি.png"  # path stripped
    assert doc.file.name.startswith("customer-docs/") and "নথি" not in doc.file.name
    assert str(tmp_path) in doc.file.path  # stored under MEDIA_ROOT
    listed = sup.get(f"{url}?customer={cust.public_id}").json()["results"]
    assert [d["kind"] for d in listed] == ["nid"] and "file" not in listed[0]
    assert sup.get(url).json()["results"] == []  # no customer filter: nothing

    dl = sup.get(f"{url}{doc.public_id}/download/")
    assert dl.status_code == 200 and b"".join(dl.streaming_content) == PNG
    assert dl["X-Content-Type-Options"] == "nosniff" and "attachment" in dl["Content-Disposition"]
    assert AuditLog.objects.filter(entity="customer_document", action="download").exists()
    assert staff("noc").get(f"{url}{doc.public_id}/download/").status_code == 403
    assert APIClient().get(f"{url}{doc.public_id}/download/").status_code == 401

    assert sup.delete(f"{url}{doc.public_id}/").status_code == 403  # delete: admin only
    assert staff("admin").delete(f"{url}{doc.public_id}/").status_code == 204
    assert sup.get(f"{url}?customer={cust.public_id}").json()["results"] == []
    assert CustomerDocument.objects.filter(deleted_at__isnull=False).count() == 1


def test_customer_geo_location_validation(db):
    admin = staff("admin")
    r = admin.post(
        "/api/v1/customers/",
        {"customer_code": "G1", "name": "G", "phone": "1", "latitude": "23.8103"},
        format="json",
    )
    assert r.status_code == 400  # both or neither
    r = admin.post(
        "/api/v1/customers/",
        {"customer_code": "G1", "name": "G", "phone": "1", "latitude": "123", "longitude": "90"},
        format="json",
    )
    assert r.status_code == 400
    r = admin.post(
        "/api/v1/customers/",
        {
            "customer_code": "G1",
            "name": "G",
            "phone": "1",
            "latitude": "23.810331",
            "longitude": "90.412521",
        },
        format="json",
    )
    assert r.status_code == 201
    assert Customer.objects.get().latitude == Decimal("23.810331")


def test_ticket_attachment_upload_list_timeline_and_download(db):
    cust = Customer.objects.create(customer_code="C1", name="T", phone="017")
    ticket = Ticket.objects.create(
        ticket_no="T1", customer=cust, category=TicketCategory.objects.create(name="X")
    )
    noc = staff("noc")
    base = f"/api/v1/crm/tickets/{ticket.public_id}/attachments/"
    assert (
        noc.post(base, {"file": f("x.exe", b"MZ\x90\x00")}, format="multipart").status_code == 400
    )
    r = noc.post(base, {"file": f("signal.pdf", PDF)}, format="multipart")
    assert r.status_code == 201 and r.json()["content_type"] == "application/pdf"
    assert noc.get(base).json()[0]["original_name"] == "signal.pdf"
    assert TicketEvent.objects.filter(ticket=ticket, body__contains="signal.pdf").exists()
    dl = noc.get(f"/api/v1/crm/attachments/{r.json()['id']}/download/")
    assert dl.status_code == 200 and b"".join(dl.streaming_content) == PDF
    tech = User.objects.create_user(username="tech", password="x")
    tech.roles.add(Role.objects.get(name="technician"))
    c = APIClient()
    c.force_authenticate(tech)
    assert c.get(f"/api/v1/crm/attachments/{r.json()['id']}/download/").status_code == 403
