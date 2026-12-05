from rest_framework.routers import DefaultRouter

from apps.monitoring.views import RadiusSessionViewSet

router = DefaultRouter()
router.register("sessions", RadiusSessionViewSet, basename="radius-session")
urlpatterns = router.urls
