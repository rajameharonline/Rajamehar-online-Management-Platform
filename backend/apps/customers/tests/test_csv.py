import csv
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.connections.models import Connection
from apps.core.models import AuditLog
from apps.customers.models import Customer, Zone
from apps.plans.models import Plan


def staff(role):
    u = User.objects.create_user(username=f"c-{role}", password="x")
    u.roles.add(Role.objects.get(name=role))
    c = APIClient()
    c.force_authenticate(u)
    return c


def upload(c, text, commit=False):
    f = SimpleUploadedFile("c.csv", text.encode("utf-8-sig"), content_type="text/csv")
    return c.post("/api/v1/customers/import/", {"file": f, "commit": commit}, format="multipart")


def test_export_csv_has_connections_no_nid_and_neutralises_formulas(db):
    zone = Zone.objects.create(name="মিরপুর", type="area")
    cust = Customer.objects.create(
        customer_code="C1", name="=HYPERLINK(1)", phone="017", zone=zone, nid_enc="SECRET"
    )
    plan = Plan.objects.create(name="20M", upload_kbps=1, download_kbps=1)
    Connection.objects.create(customer=cust, plan=plan, pppoe_username="u1")
    Customer.objects.create(
        customer_code="C2", name="Gone", phone="018", deleted_at="2026-01-01T00:00Z"
    )
    r = staff("billing").get("/api/v1/customers/export/")
    assert r.status_code == 200 and r["Content-Type"].startswith("text/csv")
    text = r.content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == 1  # soft-deleted customers are not exported
    assert rows[0]["name"] == "'=HYPERLINK(1)" and rows[0]["zone"] == "মিরপুর"
    assert rows[0]["pppoe_usernames"] == "u1" and rows[0]["plans"] == "20M"
    assert "SECRET" not in text and "nid" not in text
    assert AuditLog.objects.filter(entity="customer", action="export").exists()
    assert staff("support").get("/api/v1/customers/export/").status_code == 403


def test_import_validates_all_rows_then_creates_atomically(db):
    Zone.objects.create(name="Mirpur", type="area")
    Customer.objects.create(customer_code="OLD", name="X", phone="1")
    admin = staff("admin")
    bad = (
        "customer_code,name,phone,email,zone,joined_at\n"
        "N1,রহিম,017,,mirpur,2026-01-05\n"
        "N1,Dup,018,,,\n"  # duplicate in file
        "OLD,Exists,019,,,\n"  # code already in the DB
        "N2,Bad,020,not-an-email,Nowhere,\n"  # unknown zone
        "N3,,021,,,\n"  # name missing
        ",,,,,\n"  # blank line ignored
    )
    r = upload(admin, bad, commit=True)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 5 and body["valid"] == 1 and body["created"] == 0
    assert {(e["row"], e["field"]) for e in body["errors"]} == {
        (3, "customer_code"),
        (4, "customer_code"),
        (5, "zone"),
        (6, "name"),
    }
    assert not Customer.objects.filter(customer_code="N1").exists()  # all-or-nothing

    good = "customer_code,name,phone,zone\nN1,রহিম,'+88017,Mirpur\nN2,করিম,018,\n"
    preview = upload(admin, good).json()
    assert preview["valid"] == 2 and preview["created"] == 0 and not preview["errors"]
    assert upload(admin, good, commit=True).json()["created"] == 2
    n1 = Customer.objects.get(customer_code="N1")
    assert n1.phone == "+88017" and n1.zone.name == "Mirpur"  # apostrophe guard stripped
    assert AuditLog.objects.filter(entity="customer", action="import").count() == 1

    assert upload(admin, "name,phone\nA,1\n").status_code == 400  # missing customer_code column
    f = SimpleUploadedFile("c.csv", "customer_code,name,phone\nA,ক,1\n".encode("utf-16"))
    assert admin.post("/api/v1/customers/import/", {"file": f}).status_code == 400
    assert upload(staff("billing"), good).status_code == 403
