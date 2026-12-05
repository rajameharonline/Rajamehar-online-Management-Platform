from django.urls import path

from apps.payments.views import (
    BkashCallbackView,
    BkashCreateView,
    PaymentCreateView,
    PaymentDetailView,
)

urlpatterns = [
    path("", PaymentCreateView.as_view()),
    path("<uuid:public_id>/", PaymentDetailView.as_view()),
    path("bkash/create/", BkashCreateView.as_view()),
    path("bkash/callback/", BkashCallbackView.as_view()),
]
