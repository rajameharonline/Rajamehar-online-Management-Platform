from rest_framework.routers import DefaultRouter

from apps.billing.views import AdjustmentViewSet, InvoiceViewSet

router = DefaultRouter()
router.register("invoices", InvoiceViewSet, basename="invoice")
router.register("adjustments", AdjustmentViewSet, basename="adjustment")
urlpatterns = router.urls
