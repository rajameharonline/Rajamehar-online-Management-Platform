from django.urls import path

from apps.payments.views import (
    BkashCallbackView,
    BkashCreateView,
    PayLinkListCreateView,
    PayLinkRevokeView,
    PaymentCreateView,
    PaymentDetailView,
    PublicPayLinkCheckoutView,
    PublicPayLinkView,
)

urlpatterns = [
    path("", PaymentCreateView.as_view()),
    path("<uuid:public_id>/", PaymentDetailView.as_view()),
    path("bkash/create/", BkashCreateView.as_view()),
    path("bkash/callback/", BkashCallbackView.as_view()),
    path("pay-links/", PayLinkListCreateView.as_view()),
    path("pay-links/<uuid:public_id>/revoke/", PayLinkRevokeView.as_view()),
    path("public/pay/<str:token>/", PublicPayLinkView.as_view()),
    path("public/pay/<str:token>/bkash/", PublicPayLinkCheckoutView.as_view()),
]
