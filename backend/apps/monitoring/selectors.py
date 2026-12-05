from apps.monitoring.models import Alert, RadiusSession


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
