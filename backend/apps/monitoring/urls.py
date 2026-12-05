from rest_framework.routers import DefaultRouter

from apps.monitoring.views import AlertViewSet, RadiusSessionViewSet

router = DefaultRouter()
router.register("alerts", AlertViewSet, basename="alert")
router.register("sessions", RadiusSessionViewSet, basename="radius-session")
urlpatterns = router.urls
