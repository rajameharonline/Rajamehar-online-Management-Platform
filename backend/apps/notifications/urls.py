from rest_framework.routers import DefaultRouter

from apps.notifications.views import MessageViewSet

router = DefaultRouter()
router.register("messages", MessageViewSet, basename="message")
urlpatterns = router.urls
