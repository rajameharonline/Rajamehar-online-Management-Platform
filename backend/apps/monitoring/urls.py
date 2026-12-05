from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.monitoring.views import (
    AlertViewSet,
    ConnectionStatusLogViewSet,
    DowntimeReportView,
    IncidentViewSet,
    RadiusSessionViewSet,
)

router = DefaultRouter()
router.register("alerts", AlertViewSet, basename="alert")
router.register("incidents", IncidentViewSet, basename="incident")
router.register("status-history", ConnectionStatusLogViewSet, basename="status-history")
router.register("sessions", RadiusSessionViewSet, basename="radius-session")
urlpatterns = [path("reports/downtime/", DowntimeReportView.as_view())] + router.urls
