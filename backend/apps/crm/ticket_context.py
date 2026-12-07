"""Everything support needs about a ticket's customer on one screen (PRD §4.3 P0 "টিকেট থেকে
ডিভাইস ও কানেকশন স্ট্যাটাস দেখা"): live connection state, NAS + OLT/ONU health, last session,
open device alerts, ongoing PON outage and dues. Read-only; a fixed number of queries per
connection (a customer has a handful at most)."""

from django.db.models import Q
from rest_framework import serializers

from apps.billing.models import Invoice
from apps.billing.selectors import current_balance
from apps.connections.models import Connection
from apps.monitoring.models import Alert, Incident, RadiusSession
from apps.monitoring.selectors import with_online_status
from apps.network.models import Onu


def _health(device):
    if device is None:
        return None
    health = getattr(device, "health", None)
    return {
        "name": device.name,
        "type": device.type,
        "status": health.status if health else "unknown",
        "last_checked_at": health.last_checked_at if health else None,
    }


def ticket_context(ticket) -> dict:
    customer = ticket.customer
    if customer is None:  # system outage master ticket
        return {"customer": None, "connections": [], "dues": None}
    conns = Connection.objects.filter(customer=customer).exclude(
        status=Connection.Status.TERMINATED
    )
    if ticket.connection_id:
        conns = conns.filter(pk=ticket.connection_id)
    conns = with_online_status(conns.select_related("plan", "nas__health")).order_by("id")
    rows = []
    for c in conns:
        onus = list(Onu.objects.filter(connection=c).select_related("olt_port__device__health"))
        devices = {c.nas_id} | {o.olt_port.device_id for o in onus if o.olt_port_id}
        devices.discard(None)
        session = RadiusSession.objects.filter(connection=c).order_by("-started_at").first()
        alerts = Alert.objects.filter(resolved_at__isnull=True).filter(
            Q(device_id__in=devices, onu__isnull=True) | Q(onu__in=onus)
        )
        ports = [o.olt_port_id for o in onus if o.olt_port_id]
        outage = (
            Incident.objects.filter(olt_port_id__in=ports, ended_at__isnull=True)
            .order_by("-started_at")
            .first()
        )
        rows.append(
            {
                "id": c.public_id,
                "pppoe_username": c.pppoe_username,
                "type": c.type,
                "status": c.status,
                "plan": c.plan.name,
                "online_status": c.online_status,
                "last_online_at": c.last_online_at,
                "sync_status": c.sync_status,
                "sync_error": c.sync_error,
                "nas": _health(c.nas),
                "session": session
                and {
                    "framed_ip": session.framed_ip,
                    "mac": session.mac,
                    "started_at": session.started_at,
                    "stopped_at": session.stopped_at,
                    "mac_mismatch": session.mac_mismatch,
                },
                "onus": [
                    {
                        "id": o.public_id,
                        "serial": o.serial,
                        "status": o.status,
                        "rx_power_dbm": o.rx_power_dbm,
                        "olt": _health(o.olt_port.device) if o.olt_port_id else None,
                        "port_no": o.olt_port.port_no if o.olt_port_id else None,
                    }
                    for o in onus
                ],
                "alerts": [
                    {"kind": a.kind, "severity": a.severity, "message": a.message}
                    for a in alerts.order_by("-opened_at")[:10]
                ],
                "outage": outage and {"id": outage.pk, "started_at": outage.started_at},
            }
        )
    open_invoices = Invoice.objects.filter(
        customer=customer, status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIAL]
    )
    return {
        "customer": {
            "id": customer.public_id,
            "name": customer.name,
            "customer_code": customer.customer_code,
            "phone": customer.phone,
            "address": customer.address,
            "latitude": customer.latitude,
            "longitude": customer.longitude,
        },
        "connections": rows,
        "dues": {
            "balance": current_balance(customer),
            "open_invoices": open_invoices.count(),
            "oldest_due_date": open_invoices.order_by("due_date")
            .values_list("due_date", flat=True)
            .first(),
        },
    }


# --- response schema (OpenAPI) ---
class _Device(serializers.Serializer):
    name = serializers.CharField()
    type = serializers.CharField()
    status = serializers.CharField()
    last_checked_at = serializers.DateTimeField(allow_null=True)


class _Session(serializers.Serializer):
    framed_ip = serializers.CharField(allow_null=True)
    mac = serializers.CharField()
    started_at = serializers.DateTimeField(allow_null=True)
    stopped_at = serializers.DateTimeField(allow_null=True)
    mac_mismatch = serializers.BooleanField()


class _Onu(serializers.Serializer):
    id = serializers.UUIDField()
    serial = serializers.CharField()
    status = serializers.CharField()
    rx_power_dbm = serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True)
    olt = _Device(allow_null=True)
    port_no = serializers.IntegerField(allow_null=True)


class _Alert(serializers.Serializer):
    kind = serializers.CharField()
    severity = serializers.CharField()
    message = serializers.CharField()


class _Outage(serializers.Serializer):
    id = serializers.IntegerField()
    started_at = serializers.DateTimeField()


class _Conn(serializers.Serializer):
    id = serializers.UUIDField()
    pppoe_username = serializers.CharField(allow_null=True)
    type = serializers.CharField()
    status = serializers.CharField()
    plan = serializers.CharField()
    online_status = serializers.CharField()
    last_online_at = serializers.DateTimeField(allow_null=True)
    sync_status = serializers.CharField()
    sync_error = serializers.CharField(allow_blank=True)
    nas = _Device(allow_null=True)
    session = _Session(allow_null=True)
    onus = _Onu(many=True)
    alerts = _Alert(many=True)
    outage = _Outage(allow_null=True)


class _Customer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    customer_code = serializers.CharField()
    phone = serializers.CharField()
    address = serializers.CharField()
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)


class _Dues(serializers.Serializer):
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    open_invoices = serializers.IntegerField()
    oldest_due_date = serializers.DateField(allow_null=True)


class TicketContextSerializer(serializers.Serializer):
    customer = _Customer(allow_null=True)
    connections = _Conn(many=True)
    dues = _Dues(allow_null=True)
