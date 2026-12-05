from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.accounting.models import CashClosing, Expense, ExpenseCategory


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "is_active"]


class ExpenseSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    category = serializers.PrimaryKeyRelatedField(
        queryset=ExpenseCategory.objects.filter(is_active=True)
    )
    category_name = serializers.CharField(source="category.name", read_only=True)
    created_by = serializers.CharField(source="created_by.username", read_only=True)
    voided_by = serializers.CharField(source="voided_by.username", read_only=True, default=None)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))

    class Meta:
        model = Expense
        fields = [
            "id",
            "category",
            "category_name",
            "amount",
            "spent_on",
            "paid_via",
            "vendor",
            "note",
            "created_by",
            "created_at",
            "voided_at",
            "voided_by",
            "void_reason",
        ]
        read_only_fields = ["created_at", "voided_at", "void_reason"]


class VoidSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255)


class CashClosingSerializer(serializers.ModelSerializer):
    cashier = serializers.CharField(source="cashier.username", read_only=True)
    closed_by = serializers.CharField(source="closed_by.username", read_only=True)

    class Meta:
        model = CashClosing
        fields = [
            "id",
            "cashier",
            "business_date",
            "cash_received",
            "cash_expenses",
            "expected_cash",
            "counted_cash",
            "difference",
            "payments_count",
            "note",
            "closed_by",
            "closed_at",
        ]
        read_only_fields = fields


class CashDayQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)
    cashier = serializers.CharField(required=False, allow_blank=True)


class CashCloseSerializer(serializers.Serializer):
    business_date = serializers.DateField()
    counted_cash = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    note = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    cashier = serializers.CharField(required=False, allow_blank=True, default="")


class CashSummarySerializer(serializers.Serializer):
    cashier = serializers.CharField()
    business_date = serializers.DateField()
    cash_received = serializers.DecimalField(max_digits=12, decimal_places=2)
    cash_expenses = serializers.DecimalField(max_digits=12, decimal_places=2)
    expected_cash = serializers.DecimalField(max_digits=12, decimal_places=2)
    payments_count = serializers.IntegerField()
    closing = CashClosingSerializer(allow_null=True)


class PeriodSerializer(serializers.Serializer):
    """`?start=&end=` (inclusive), default this month so far; at most 366 days."""

    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, attrs):
        today = timezone.localdate()
        start = attrs.get("start") or today.replace(day=1)
        end = attrs.get("end") or today
        if end < start:
            raise serializers.ValidationError("end must not be before start")
        if end - start > timedelta(days=366):
            raise serializers.ValidationError("period longer than 366 days")
        return {"start": start, "end": end}


M = {"max_digits": 14, "decimal_places": 2}


class _Named(serializers.Serializer):
    category = serializers.CharField()
    amount = serializers.DecimalField(**M)


class _Method(serializers.Serializer):
    method = serializers.CharField()
    amount = serializers.DecimalField(**M)
    count = serializers.IntegerField()


class _Revenue(serializers.Serializer):
    invoiced = serializers.DecimalField(**M)
    vat = serializers.DecimalField(**M)
    late_fees = serializers.DecimalField(**M)
    credits = serializers.DecimalField(**M)
    net = serializers.DecimalField(**M)


class _Expenses(serializers.Serializer):
    total = serializers.DecimalField(**M)
    by_category = _Named(many=True)


class _Cash(serializers.Serializer):
    collected = serializers.DecimalField(**M)
    by_method = _Method(many=True)
    expenses = serializers.DecimalField(**M)
    net = serializers.DecimalField(**M)


class PnlReportSerializer(serializers.Serializer):
    start = serializers.DateField()
    end = serializers.DateField()
    revenue = _Revenue()
    expenses = _Expenses()
    profit = serializers.DecimalField(**M)
    cash = _Cash()


class _Buckets(serializers.Serializer):
    not_due = serializers.DecimalField(**M)
    d1_30 = serializers.DecimalField(**M)
    d31_60 = serializers.DecimalField(**M)
    d61_90 = serializers.DecimalField(**M)
    d90_plus = serializers.DecimalField(**M)


class _DueCustomer(serializers.Serializer):
    customer = serializers.UUIDField()
    customer_name = serializers.CharField()
    customer_code = serializers.CharField()
    due = serializers.DecimalField(**M)
    invoices = serializers.IntegerField()
    oldest_days = serializers.IntegerField()


class DuesReportSerializer(serializers.Serializer):
    as_of = serializers.DateField()
    total = serializers.DecimalField(**M)
    customers_count = serializers.IntegerField()
    buckets = _Buckets()
    customers = _DueCustomer(many=True)
