from rest_framework.routers import DefaultRouter

from apps.plans.views import PlanViewSet

router = DefaultRouter()
router.register("", PlanViewSet, basename="plan")
urlpatterns = router.urls
