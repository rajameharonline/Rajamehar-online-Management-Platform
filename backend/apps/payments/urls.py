from django.urls import path

from apps.payments.views import PaymentCreateView

urlpatterns = [path("", PaymentCreateView.as_view())]
