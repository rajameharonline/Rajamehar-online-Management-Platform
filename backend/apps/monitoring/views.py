from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.services import audit
from apps.monitoring.selectors import alerts_queryset, incidents_queryset, sessions_queryset
from apps.monitoring.serializers import (
    AlertSerializer,
    IncidentSerializer,
    RadiusSessionSerializer,
)
from apps.monitoring.services import acknowledge_alert
from common.permissions import ADMIN, NOC, SUPPORT, HasRole


class RadiusSessionViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Read-only session log. Filters: `?connection=<public_id>`, `?mac_mismatch=true`."""

    serializer_class = RadiusSessionSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    def get_queryset(self):
        return sessions_queryset(self.request.query_params)


class AlertViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Alerts are opened/resolved only by the health checker; staff can only acknowledge.
    Filters: `?open=true`, `?device=<public_id>`."""

    serializer_class = AlertSerializer
    permission_classes = [HasRole]

    @property
    def allowed_roles(self):
        return [ADMIN, NOC] if self.action == "acknowledge" else [ADMIN, NOC, SUPPORT]

    def get_queryset(self):
        return alerts_queryset(self.request.query_params)

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        alert = self.get_object()
        try:
            alert = acknowledge_alert(alert, request.user)
        except ValueError:
            return Response({"detail": "ইতিমধ্যে স্বীকৃত"}, status=409)
        audit(request.user, "acknowledge", "alert", alert.pk, {"device": alert.device.public_id})
        return Response(AlertSerializer(alert).data)


class IncidentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """PON outages, opened/ended only by the OLT poller. Filters: `?open=true`, `?device=`."""

    serializer_class = IncidentSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    def get_queryset(self):
        return incidents_queryset(self.request.query_params)
