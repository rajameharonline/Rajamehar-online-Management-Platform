from rest_framework.routers import DefaultRouter

from apps.network.views import CredentialRefViewSet, DeviceViewSet, OltPortViewSet, OnuViewSet

router = DefaultRouter()
router.register("devices", DeviceViewSet, basename="device")
router.register("credentials", CredentialRefViewSet, basename="credential")
router.register("olt-ports", OltPortViewSet, basename="olt-port")
router.register("onus", OnuViewSet, basename="onu")
urlpatterns = router.urls
