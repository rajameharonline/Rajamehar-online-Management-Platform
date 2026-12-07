"""Branch / POP / area hierarchy (PRD §4.1 P1 "মাল্টি-ব্রাঞ্চ/জোন ও POP ম্যানেজমেন্ট").

Zones are few (tens, not thousands), so the tree is walked in Python. Stats are computed with one
aggregate query per metric over the whole table and then rolled up to ancestors."""

from collections import defaultdict
from decimal import Decimal

from django.db.models import Count, F, Sum

from apps.customers.models import Customer, Zone

ALLOWED_CHILD = {None: {"branch", "pop", "area"}, "branch": {"pop", "area"}, "pop": {"area"}}


class ZoneError(Exception):
    pass


def children_map() -> dict[int | None, list[int]]:
    tree: dict[int | None, list[int]] = defaultdict(list)
    for pk, parent in Zone.objects.values_list("pk", "parent_id"):
        tree[parent].append(pk)
    return tree


def descendant_ids(zone_id: int, tree=None) -> list[int]:
    """The zone itself and every zone under it."""
    tree = tree if tree is not None else children_map()
    out, stack = [], [zone_id]
    while stack:
        pk = stack.pop()
        out.append(pk)
        stack.extend(tree.get(pk, []))
    return out


def validate_parent(zone: Zone | None, parent: Zone | None, type_: str) -> None:
    """No cycles; a branch holds POPs/areas, a POP holds areas, an area holds nothing."""
    parent_type = parent.type if parent else None
    if type_ not in ALLOWED_CHILD.get(parent_type, set()):
        raise ZoneError(f"a {type_} cannot be placed under a {parent_type or 'root'}")
    if zone and zone.pk and parent:
        if parent.pk in descendant_ids(zone.pk):
            raise ZoneError("a zone cannot be moved under itself or its own child")
        if zone.type != type_ and Zone.objects.filter(parent=zone).exists():
            for child in Zone.objects.filter(parent=zone):
                if child.type not in ALLOWED_CHILD.get(type_, set()):
                    raise ZoneError("existing child zones do not fit the new type")


def zone_stats() -> dict[int, dict]:
    """Per zone, including everything under it: customers, active connections, devices, dues."""
    from apps.billing.models import Invoice
    from apps.connections.models import Connection
    from apps.network.models import Device

    own: dict[int, dict] = defaultdict(
        lambda: {"customers": 0, "active_connections": 0, "devices": 0, "dues": Decimal("0")}
    )
    live = Customer.objects.filter(deleted_at__isnull=True, zone__isnull=False)
    for row in live.values("zone").annotate(n=Count("id")):
        own[row["zone"]]["customers"] = row["n"]
    conns = Connection.objects.filter(status="active", customer__deleted_at__isnull=True)
    for row in conns.values("customer__zone").annotate(n=Count("id")):
        if row["customer__zone"]:
            own[row["customer__zone"]]["active_connections"] = row["n"]
    devs = Device.objects.filter(deleted_at__isnull=True, zone__isnull=False)
    for row in devs.values("zone").annotate(n=Count("id")):
        own[row["zone"]]["devices"] = row["n"]
    open_inv = Invoice.objects.filter(status__in=["issued", "partial"])
    for row in open_inv.values("customer__zone").annotate(d=Sum(F("total") - F("paid_amount"))):
        if row["customer__zone"]:
            own[row["customer__zone"]]["dues"] = row["d"] or Decimal("0")

    tree = children_map()
    totals: dict[int, dict] = {}
    for pk in Zone.objects.values_list("pk", flat=True):
        agg = {"customers": 0, "active_connections": 0, "devices": 0, "dues": Decimal("0")}
        for sub in descendant_ids(pk, tree):
            for k in agg:
                agg[k] += own[sub][k]
        totals[pk] = agg
    return totals


def delete_zone(zone: Zone) -> None:
    """Only an empty zone: no children, customers (even soft-deleted ones) or devices."""
    from apps.network.models import Device

    if Zone.objects.filter(parent=zone).exists():
        raise ZoneError("zone has child zones")
    if Customer.objects.filter(zone=zone).exists() or Device.objects.filter(zone=zone).exists():
        raise ZoneError("zone still has customers or devices; move them first")
    zone.delete()
