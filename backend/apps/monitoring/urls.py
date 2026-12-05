from rest_framework.routers import DefaultRouter

from apps.monitoring.views import AlertViewSet, IncidentViewSet, RadiusSessionViewSet

router = DefaultRouter()
router.register("alerts", AlertViewSet, basename="alert")
router.register("incidents", IncidentViewSet, basename="incident")
router.register("sessions", RadiusSessionViewSet, basename="radius-session")
urlpatterns = router.urls
