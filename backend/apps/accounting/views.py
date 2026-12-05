from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounting import services as svc
from apps.accounting.models import CashClosing, Expense, ExpenseCategory
from apps.accounting.reports import dues_report, pnl_report
from apps.accounting.serializers import (
    CashCloseSerializer,
    CashClosingSerializer,
    CashDayQuerySerializer,
    CashSummarySerializer,
    DuesReportSerializer,
    ExpenseCategorySerializer,
    ExpenseSerializer,
    PeriodSerializer,
    PnlReportSerializer,
    VoidSerializer,
)
from apps.accounts.models import User
from apps.core.services import audit
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, HasRole

FINANCE = [ADMIN, BILLING]


class _Conflict(APIException):
    status_code = 409
    default_code = "conflict"


def _is_admin(user) -> bool:
    return user.is_superuser or user.roles.filter(name=ADMIN).exists()


class ExpenseCategoryViewSet(AuditedMixin, viewsets.ModelViewSet):
    entity = "expense_category"
    queryset = ExpenseCategory.objects.order_by("name")
    serializer_class = ExpenseCategorySerializer
    permission_classes = [HasRole]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "head", "options"]  # deactivate, never delete

    @property
    def allowed_roles(self):
        return FINANCE if self.request.method in ("GET", "HEAD", "OPTIONS") else [ADMIN]


class ExpenseViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Expenses are never edited or deleted; a mistake is voided (admin, with a reason).
    POST needs an `Idempotency-Key` header. Filters: `?start=&end=&category=&voided=true`."""

    serializer_class = ExpenseSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"

    @property
    def allowed_roles(self):
        return [ADMIN] if self.action == "void" else FINANCE

    def get_queryset(self):
        p = self.request.query_params
        qs = Expense.objects.select_related("category", "created_by", "voided_by").order_by(
            "-spent_on", "-id"
        )
        if p.get("start"):
            qs = qs.filter(spent_on__gte=p["start"])
        if p.get("end"):
            qs = qs.filter(spent_on__lte=p["end"])
        if p.get("category", "").isdigit():
            qs = qs.filter(category_id=int(p["category"]))
        if self.action == "list" and p.get("voided") not in ("true", "1"):
            qs = qs.filter(voided_at__isnull=True)
        return qs

    @extend_schema(
        parameters=[
            OpenApiParameter("Idempotency-Key", str, OpenApiParameter.HEADER, required=True)
        ]
    )
    def create(self, request):
        key = request.headers.get("Idempotency-Key")
        if not key:
            return Response({"detail": "Idempotency-Key header required"}, status=400)
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            exp = svc.create_expense(
                by=request.user, idempotency_key=f"{request.user.pk}:{key}", **ser.validated_data
            )
        except svc.AccountingError as exc:
            raise _Conflict(str(exc)) from exc
        audit(request.user, "create", "expense", exp.public_id, {"amount": exp.amount})
        return Response(self.get_serializer(exp).data, status=201)

    @extend_schema(request=VoidSerializer, responses=ExpenseSerializer)
    @action(detail=True, methods=["post"])
    def void(self, request, public_id=None):
        ser = VoidSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            exp = svc.void_expense(
                self.get_object(), by=request.user, reason=ser.validated_data["reason"]
            )
        except svc.AccountingError as exc:
            raise _Conflict(str(exc)) from exc
        audit(request.user, "void", "expense", exp.public_id, {"reason": exp.void_reason})
        return Response(self.get_serializer(exp).data)


class CashClosingViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Daily cash closing. A billing user closes their own day; an admin may close (and see)
    any cashier's. `GET .../today/?date=&cashier=` shows the expected cash before closing."""

    serializer_class = CashClosingSerializer
    permission_classes = [HasRole]
    allowed_roles = FINANCE

    def get_queryset(self):
        qs = CashClosing.objects.select_related("cashier", "closed_by").order_by(
            "-business_date", "-id"
        )
        return qs if _is_admin(self.request.user) else qs.filter(cashier=self.request.user)

    def _cashier(self, username):
        if not username or username == self.request.user.username:
            return self.request.user
        if not _is_admin(self.request.user):
            raise ValidationError({"cashier": "only an admin can act for another cashier"})
        return get_object_or_404(User, username=username, is_active=True)

    @extend_schema(parameters=[CashDayQuerySerializer], responses=CashSummarySerializer)
    @action(detail=False, methods=["get"])
    def today(self, request):
        q = CashDayQuerySerializer(data=request.query_params)
        q.is_valid(raise_exception=True)
        from django.utils import timezone

        cashier = self._cashier(q.validated_data.get("cashier"))
        data = svc.cash_summary(cashier, q.validated_data.get("date") or timezone.localdate())
        return Response(CashSummarySerializer({**data, "cashier": cashier.username}).data)

    @extend_schema(request=CashCloseSerializer, responses={201: CashClosingSerializer})
    def create(self, request):
        ser = CashCloseSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        cashier = self._cashier(d["cashier"])
        try:
            closing = svc.close_cash(
                cashier, d["business_date"], d["counted_cash"], by=request.user, note=d["note"]
            )
        except svc.AccountingError as exc:
            raise _Conflict(str(exc)) from exc
        audit(
            request.user,
            "close",
            "cash_closing",
            closing.pk,
            {
                "cashier": cashier.username,
                "date": closing.business_date,
                "diff": closing.difference,
            },
        )
        return Response(CashClosingSerializer(closing).data, status=201)


class PnlReportView(APIView):
    permission_classes = [HasRole]
    allowed_roles = FINANCE

    @extend_schema(parameters=[PeriodSerializer], responses=PnlReportSerializer)
    def get(self, request):
        q = PeriodSerializer(data=request.query_params)
        q.is_valid(raise_exception=True)
        return Response(PnlReportSerializer(pnl_report(**q.validated_data)).data)


class DuesReportView(APIView):
    permission_classes = [HasRole]
    allowed_roles = FINANCE

    @extend_schema(responses=DuesReportSerializer)
    def get(self, request):
        return Response(DuesReportSerializer(dues_report()).data)
