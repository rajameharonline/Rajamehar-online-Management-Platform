from datetime import timedelta

from django.conf import settings
from django.db.models import (
    Case,
    CharField,
    DateTimeField,
    Exists,
    OuterRef,
    Prefetch,
    Q,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.crm.models import Ticket
from apps.monitoring.models import (
    Alert,
    ConnectionStatusLog,
    Incident,
    IncidentConnection,
    RadiusSession,
)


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


def with_online_status(qs):
    """Annotate a Connection queryset with live status (PRD §6.1 P0 "কানেকশন স্ট্যাটাস"):
    `pppoe_status` from the newest RADIUS session — online if open and updated within
    RADIUS_SESSION_STALE_MINUTES, offline if stopped, unknown if stale or none;
    `onu_status` from bound ONUs (online beats offline beats unknown; "" if no ONU);
    `online_status` = pppoe_status when known (the PPPoE session *is* the service), else the ONU's;
    `last_online_at` = newest session's last update/stop/start time. One query, filterable."""
    from apps.network.models import Onu

    latest = RadiusSession.objects.filter(connection=OuterRef("pk")).order_by("-started_at", "-id")
    cutoff = timezone.now() - timedelta(minutes=settings.RADIUS_SESSION_STALE_MINUTES)
    onus = Onu.objects.filter(connection=OuterRef("pk"))
    text = CharField()
    return (
        qs.annotate(
            _s_id=Subquery(latest.values("id")[:1]),
            _s_stopped=Subquery(latest.values("stopped_at")[:1]),
            _s_seen=Subquery(
                latest.annotate(seen=Coalesce("stopped_at", "last_update_at", "started_at")).values(
                    "seen"
                )[:1],
                output_field=DateTimeField(),
            ),
            _onu_any=Exists(onus),
            _onu_on=Exists(onus.filter(status=Onu.Status.ONLINE)),
            _onu_off=Exists(onus.filter(status=Onu.Status.OFFLINE)),
        )
        .annotate(
            pppoe_status=Case(
                When(_s_id__isnull=True, then=Value("unknown")),
                When(_s_stopped__isnull=False, then=Value("offline")),
                When(_s_seen__gte=cutoff, then=Value("online")),
                default=Value("unknown"),
                output_field=text,
            ),
            onu_status=Case(
                When(_onu_any=False, then=Value("")),
                When(_onu_on=True, then=Value("online")),
                When(_onu_off=True, then=Value("offline")),
                default=Value("unknown"),
                output_field=text,
            ),
            last_online_at=Case(
                When(_s_stopped__isnull=False, then="_s_stopped"),
                default="_s_seen",
                output_field=DateTimeField(),
            ),
        )
        .annotate(
            online_status=Case(
                When(Q(pppoe_status__in=["online", "offline"]), then="pppoe_status"),
                When(onu_status__in=["online", "offline"], then="onu_status"),
                default=Value("unknown"),
                output_field=text,
            )
        )
    )


def status_history_queryset(params):
    qs = ConnectionStatusLog.objects.order_by("-changed_at", "-id")
    if params.get("connection"):
        qs = qs.filter(connection__public_id=params["connection"])
    return qs
