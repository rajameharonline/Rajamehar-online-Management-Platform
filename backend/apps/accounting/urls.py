from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounting.views import (
    CashClosingViewSet,
    DuesReportView,
    ExpenseCategoryViewSet,
    ExpenseViewSet,
    PnlReportView,
)

router = DefaultRouter()
router.register("expense-categories", ExpenseCategoryViewSet, basename="expense-category")
router.register("expenses", ExpenseViewSet, basename="expense")
router.register("cash-closings", CashClosingViewSet, basename="cash-closing")
urlpatterns = [
    path("reports/pnl/", PnlReportView.as_view()),
    path("reports/dues/", DuesReportView.as_view()),
] + router.urls
