from django.db.models import Prefetch

from apps.crm.models import Ticket
from apps.monitoring.models import Alert, Incident, IncidentConnection, RadiusSession


def sessions_queryset(params):
    qs = RadiusSession.objects.select_related("connection").order_by("-started_at", "-id")
    if params.get("connection"):
        qs = qs.filter(connection__public_id=params["connection"])
    if params.get("mac_mismatch") in ("true", "1"):
        qs = qs.filter(mac_mismatch=True)
    return qs


def alerts_queryset(params):
    qs = Alert.objects.select_related("device", "ack_by", "onu").order_by("-opened_at", "-id")
    if params.get("open") in ("true", "1"):
        qs = qs.filter(resolved_at__isnull=True)
    if params.get("device"):
        qs = qs.filter(device__public_id=params["device"])
    return qs


def incidents_queryset(params):
    qs = (
        Incident.objects.select_related("device", "olt_port")
        .prefetch_related(
            Prefetch("tickets", queryset=Ticket.objects.order_by("id")),
            Prefetch(
                "connections",
                queryset=IncidentConnection.objects.select_related("connection__customer"),
            ),
        )
        .order_by("-started_at", "-id")
    )
    if params.get("open") in ("true", "1"):
        qs = qs.filter(ended_at__isnull=True)
    if params.get("device"):
        qs = qs.filter(device__public_id=params["device"])
    return qs
