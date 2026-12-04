from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import MeView, RoleViewSet, StaffViewSet

router = DefaultRouter()
router.register("staff", StaffViewSet, basename="staff")
router.register("roles", RoleViewSet, basename="role")
urlpatterns = [path("me/", MeView.as_view()), *router.urls]
