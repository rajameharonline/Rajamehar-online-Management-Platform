from rest_framework.routers import DefaultRouter

from apps.network.views import CredentialRefViewSet, DeviceViewSet

router = DefaultRouter()
router.register("devices", DeviceViewSet, basename="device")
router.register("credentials", CredentialRefViewSet, basename="credential")
urlpatterns = router.urls
