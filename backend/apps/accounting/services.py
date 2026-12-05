from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Count, Sum
from django.utils import timezone

from apps.accounting.models import CashClosing, Expense
from apps.payments.models import Payment

ZERO = Decimal("0.00")


class AccountingError(ValueError):
    """Business-rule refusal (HTTP 409)."""


def day_bounds(day: date):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(day, time.min), tz)
    return start, start + timedelta(days=1)


@transaction.atomic
def create_expense(*, by, idempotency_key: str, **fields) -> Expense:
    existing = Expense.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        return existing
    if fields["amount"] <= 0:
        raise AccountingError("amount must be positive")
    if fields["spent_on"] > timezone.localdate():
        raise AccountingError("spent_on is in the future")
    return Expense.objects.create(created_by=by, idempotency_key=idempotency_key, **fields)


@transaction.atomic
def void_expense(expense: Expense, *, by, reason: str) -> Expense:
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    if expense.voided_at:
        raise AccountingError("expense is already voided")
    if (
        CashClosing.objects.filter(
            cashier=expense.created_by, business_date=expense.spent_on
        ).exists()
        and expense.paid_via == Expense.PaidVia.CASH
    ):
        raise AccountingError("that day's cash is already closed; enter a correcting entry")
    expense.voided_at, expense.voided_by, expense.void_reason = timezone.now(), by, reason
    expense.save(update_fields=["voided_at", "voided_by", "void_reason", "updated_at"])
    return expense


def cash_summary(cashier, day: date) -> dict:
    """Cash this cashier is holding for `day`: successful cash payments they received minus
    non-voided cash expenses they entered for that day."""
    lo, hi = day_bounds(day)
    pay = Payment.objects.filter(
        received_by=cashier,
        method=Payment.Method.CASH,
        status=Payment.Status.SUCCESS,
        paid_at__gte=lo,
        paid_at__lt=hi,
    ).aggregate(total=Sum("amount"), n=Count("id"))
    spent = Expense.objects.filter(
        created_by=cashier,
        paid_via=Expense.PaidVia.CASH,
        spent_on=day,
        voided_at__isnull=True,
    ).aggregate(total=Sum("amount"))["total"]
    received, expenses = pay["total"] or ZERO, spent or ZERO
    closing = CashClosing.objects.filter(cashier=cashier, business_date=day).first()
    return {
        "business_date": day,
        "cash_received": received,
        "cash_expenses": expenses,
        "expected_cash": received - expenses,
        "payments_count": pay["n"],
        "closing": closing,
    }


def close_cash(cashier, day: date, counted: Decimal, *, by, note: str = "") -> CashClosing:
    if day > timezone.localdate():
        raise AccountingError("cannot close a future day")
    if counted < 0:
        raise AccountingError("counted cash cannot be negative")
    s = cash_summary(cashier, day)
    try:
        with transaction.atomic():
            return CashClosing.objects.create(
                cashier=cashier,
                business_date=day,
                cash_received=s["cash_received"],
                cash_expenses=s["cash_expenses"],
                expected_cash=s["expected_cash"],
                counted_cash=counted,
                difference=counted - s["expected_cash"],
                payments_count=s["payments_count"],
                note=note,
                closed_by=by,
            )
    except IntegrityError as exc:
        raise AccountingError("this day is already closed for that cashier") from exc
