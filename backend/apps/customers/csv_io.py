"""Bulk customer CSV export/import (PRD §4.1 P0 "বাল্ক ইমপোর্ট/এক্সপোর্ট").

Export never includes NID. Cells that a spreadsheet would run as a formula (= + - @, tab, CR) are
prefixed with an apostrophe (CSV injection); import strips that prefix again, so files round-trip.
Import is create-only and all-or-nothing: any invalid row means nothing is written.
"""

import csv
import io

from django.db import transaction

from apps.connections.models import Connection
from apps.customers.models import Zone
from apps.customers.serializers import CustomerSerializer

COLUMNS = ["customer_code", "name", "phone", "email", "address", "zone", "joined_at"]
EXPORT_COLUMNS = COLUMNS + ["status", "pppoe_usernames", "plans"]
REQUIRED = {"customer_code", "name", "phone"}
MAX_ROWS = 5000
MAX_BYTES = 2 * 1024 * 1024
_FORMULA = ("=", "+", "-", "@", "\t", "\r")


class ImportFileError(Exception):
    """The file as a whole is unusable (encoding, size, header)."""


def _safe(value) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(_FORMULA) else text


def _unsafe(text: str) -> str:
    text = (text or "").strip()
    return text[1:] if text.startswith("'") and text[1:].startswith(_FORMULA) else text


def export_csv(queryset) -> str:
    conns: dict[int, list[Connection]] = {}
    for c in Connection.objects.filter(customer__in=queryset).select_related("plan").order_by("id"):
        conns.setdefault(c.customer_id, []).append(c)
    out = io.StringIO()
    out.write("﻿")  # BOM so Excel opens Bengali text as UTF-8
    w = csv.writer(out)
    w.writerow(EXPORT_COLUMNS)
    for cust in queryset.select_related("zone"):
        mine = conns.get(cust.pk, [])
        w.writerow(
            [
                _safe(v)
                for v in (
                    cust.customer_code,
                    cust.name,
                    cust.phone,
                    cust.email,
                    cust.address,
                    cust.zone.name if cust.zone else "",
                    cust.joined_at or "",
                    cust.status,
                    " ".join(c.pppoe_username for c in mine),
                    " ".join(sorted({c.plan.name for c in mine})),
                )
            ]
        )
    return out.getvalue()


def _read(raw: bytes) -> list[dict]:
    if len(raw) > MAX_BYTES:
        raise ImportFileError("file_too_large")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportFileError("not_utf8") from exc
    reader = csv.DictReader(io.StringIO(text))
    header = {(h or "").strip() for h in (reader.fieldnames or [])}
    if not REQUIRED <= header:
        raise ImportFileError("missing_columns:" + ",".join(sorted(REQUIRED - header)))
    rows = []
    for row in reader:
        if len(rows) >= MAX_ROWS:
            raise ImportFileError("too_many_rows")
        clean = {(k or "").strip(): _unsafe(v) for k, v in row.items() if k}
        if any(clean.values()):  # skip blank lines
            rows.append(clean)
    return rows


def import_csv(raw: bytes, commit: bool) -> dict:
    """Validate every row; create all of them only when `commit` and there are no errors."""
    rows = _read(raw)
    zones = {z.name.strip().lower(): z.pk for z in Zone.objects.all()}
    errors, valid, seen = [], [], set()
    for line, row in enumerate(rows, start=2):  # line 1 is the header
        code = row.get("customer_code", "")
        if code and code.lower() in seen:
            errors.append({"row": line, "field": "customer_code", "message": "duplicate in file"})
            continue
        seen.add(code.lower())
        zone_name = row.get("zone", "")
        data = {k: row.get(k, "") for k in COLUMNS if k != "zone"}
        data["joined_at"] = data["joined_at"] or None
        if zone_name:
            if zone_name.lower() not in zones:
                errors.append({"row": line, "field": "zone", "message": "unknown zone"})
                continue
            data["zone"] = zones[zone_name.lower()]
        ser = CustomerSerializer(data=data)
        if not ser.is_valid():
            for field, msgs in ser.errors.items():
                errors.append({"row": line, "field": field, "message": str(msgs[0])})
            continue
        valid.append(ser)
    created = 0
    if commit and not errors and valid:
        with transaction.atomic():
            for ser in valid:
                ser.save()
            created = len(valid)
    return {"total": len(rows), "valid": len(valid), "created": created, "errors": errors[:200]}
