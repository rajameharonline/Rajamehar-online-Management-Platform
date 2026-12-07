from rest_framework.routers import DefaultRouter

from apps.customers.views import CustomerDocumentViewSet, CustomerViewSet
from apps.customers.zone_views import ZoneViewSet

router = DefaultRouter()
router.register("zones", ZoneViewSet, basename="zone")  # before ""
router.register("documents", CustomerDocumentViewSet, basename="customer-document")  # before ""
router.register("", CustomerViewSet, basename="customer")
urlpatterns = router.urls
