from rest_framework.routers import DefaultRouter

from apps.customers.views import CustomerDocumentViewSet, CustomerViewSet

router = DefaultRouter()
router.register("documents", CustomerDocumentViewSet, basename="customer-document")  # before ""
router.register("", CustomerViewSet, basename="customer")
urlpatterns = router.urls
