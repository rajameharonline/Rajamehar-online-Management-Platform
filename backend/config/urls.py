from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.views import health

api_v1 = [
    path("auth/token/", TokenObtainPairView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("accounts/", include("apps.accounts.urls")),
    path("core/", include("apps.core.urls")),
    path("customers/", include("apps.customers.urls")),
    path("plans/", include("apps.plans.urls")),
    path("connections/", include("apps.connections.urls")),
    path("network/", include("apps.network.urls")),
    path("billing/", include("apps.billing.urls")),
    path("payments/", include("apps.payments.urls")),
    path("crm/", include("apps.crm.urls")),
    path("monitoring/", include("apps.monitoring.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("accounting/", include("apps.accounting.urls")),
]
urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health),
    path("api/v1/", include(api_v1)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]
