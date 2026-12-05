from apps.monitoring.models import RadiusSession


def sessions_queryset(params):
    qs = RadiusSession.objects.select_related("connection").order_by("-started_at", "-id")
    if params.get("connection"):
        qs = qs.filter(connection__public_id=params["connection"])
    if params.get("mac_mismatch") in ("true", "1"):
        qs = qs.filter(mac_mismatch=True)
    return qs
