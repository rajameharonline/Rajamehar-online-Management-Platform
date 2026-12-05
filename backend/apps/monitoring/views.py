from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.services import audit
from apps.monitoring.reports import downtime_report
from apps.monitoring.selectors import (
    alerts_queryset,
    incidents_queryset,
    sessions_queryset,
    status_history_queryset,
)
from apps.monitoring.serializers import (
    AlertSerializer,
    ConnectionStatusLogSerializer,
    ConnectionUsageSerializer,
    DowntimeQuerySerializer,
    DowntimeReportSerializer,
    IncidentSerializer,
    RadiusSessionSerializer,
    TopUserSerializer,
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


class ConnectionStatusLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Live-status transitions (online/offline/unknown). Filter: `?connection=<public_id>`."""

    serializer_class = ConnectionStatusLogSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    def get_queryset(self):
        return status_history_queryset(self.request.query_params)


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


class DowntimeReportView(APIView):
    """Downtime (PON outages) per port and per connection + ticket SLA for a period."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    @extend_schema(
        parameters=[
            OpenApiParameter("start", str, description="YYYY-MM-DD, default 1st of this month"),
            OpenApiParameter("end", str, description="YYYY-MM-DD inclusive, default today"),
        ],
        responses=DowntimeReportSerializer,
    )
    def get(self, request):
        q = DowntimeQuerySerializer(data=request.query_params)
        q.is_valid(raise_exception=True)
        report = downtime_report(q.validated_data["start"], q.validated_data["end"])
        return Response(DowntimeReportSerializer(report).data)


def _month(request):
    from rest_framework.exceptions import ValidationError

    from apps.monitoring.usage import parse_month

    try:
        return parse_month(request.query_params.get("month"))
    except ValueError as exc:
        raise ValidationError({"month": "use YYYY-MM"}) from exc


MONTH = OpenApiParameter("month", str, description="YYYY-MM, default this month")


class ConnectionUsageView(APIView):
    """Daily traffic of one connection for a month + the last 12 months' totals."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    @extend_schema(parameters=[MONTH], responses=ConnectionUsageSerializer)
    def get(self, request, public_id):
        from django.shortcuts import get_object_or_404

        from apps.connections.models import Connection
        from apps.monitoring.usage import connection_usage

        conn = get_object_or_404(Connection, public_id=public_id)
        return Response(ConnectionUsageSerializer(connection_usage(conn, _month(request))).data)


class TopUsersView(APIView):
    """Connections with the most traffic in a month (`?limit=`, max 100)."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    @extend_schema(
        parameters=[MONTH, OpenApiParameter("limit", int)], responses=TopUserSerializer(many=True)
    )
    def get(self, request):
        from apps.monitoring.usage import top_users

        limit = request.query_params.get("limit", "20")
        limit = min(int(limit), 100) if limit.isdigit() else 20
        return Response(TopUserSerializer(top_users(_month(request), limit), many=True).data)
