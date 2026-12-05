"""Finance reports (PRD §4.2 P1 "রিপোর্ট (আয়, বকেয়া, মিনি-P&L)"). Read-only.

Mini P&L, accrual basis: revenue = invoices for service months in the period (total, VAT
separated) + approved late fees − approved discounts/credit notes/waivers (by approval date);
expenses = non-voided expenses by `spent_on`. Cash flow is shown separately: successful payments
by `paid_at` per method, minus expenses. Dues: open invoices aged by due date."""

from collections import OrderedDict
from datetime import date
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.utils import timezone

from apps.accounting.models import Expense
from apps.accounting.services import day_bounds
from apps.billing.models import Adjustment, Invoice
from apps.payments.models import Payment

ZERO = Decimal("0.00")
CREDIT_KINDS = ("discount", "credit_note", "waiver")


def _sum(qs, field="amount"):
    return qs.aggregate(t=Sum(field))["t"] or ZERO


def pnl_report(start: date, end: date) -> dict:
    lo, _ = day_bounds(start)
    _, hi = day_bounds(end)
    invoices = Invoice.objects.filter(period_month__gte=start.replace(day=1), period_month__lte=end)
    invoices = invoices.exclude(status__in=[Invoice.Status.VOID, Invoice.Status.DRAFT])
    invoiced = _sum(invoices, "total")
    vat = _sum(invoices, "vat")
    approved = Adjustment.objects.filter(approved_at__gte=lo, approved_at__lt=hi)
    late_fees = _sum(approved.filter(kind="late_fee"))
    credits = _sum(approved.filter(kind__in=CREDIT_KINDS))
    revenue = invoiced - vat + late_fees - credits

    expenses = Expense.objects.filter(
        spent_on__gte=start, spent_on__lte=end, voided_at__isnull=True
    )
    by_cat = [
        {"category": r["category__name"], "amount": r["t"]}
        for r in expenses.values("category__name").annotate(t=Sum("amount")).order_by("-t")
    ]
    expense_total = _sum(expenses)

    paid = Payment.objects.filter(status=Payment.Status.SUCCESS, paid_at__gte=lo, paid_at__lt=hi)
    by_method = [
        {"method": r["method"], "amount": r["t"], "count": r["n"]}
        for r in paid.values("method").annotate(t=Sum("amount"), n=Count("id")).order_by("-t")
    ]
    collected = _sum(paid)
    return {
        "start": start,
        "end": end,
        "revenue": {
            "invoiced": invoiced,
            "vat": vat,
            "late_fees": late_fees,
            "credits": credits,
            "net": revenue,
        },
        "expenses": {"total": expense_total, "by_category": by_cat},
        "profit": revenue - expense_total,
        "cash": {
            "collected": collected,
            "by_method": by_method,
            "expenses": expense_total,
            "net": collected - expense_total,
        },
    }


BUCKETS = (("not_due", None, 0), ("d1_30", 1, 30), ("d31_60", 31, 60), ("d61_90", 61, 90))


def dues_report(as_of: date | None = None, top: int = 50) -> dict:
    """Open invoices (issued/partial) aged by days past due date; top customers by amount due."""
    as_of = as_of or timezone.localdate()
    buckets = OrderedDict((k, ZERO) for k, *_ in BUCKETS)
    buckets["d90_plus"] = ZERO
    per_customer: dict = {}
    for inv in (
        Invoice.objects.filter(status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIAL])
        .annotate(due=F("total") - F("paid_amount"))
        .filter(due__gt=0)
        .select_related("customer")
        .only("due_date", "total", "paid_amount", "customer__name", "customer__customer_code")
    ):
        late = (as_of - inv.due_date).days
        key = "d90_plus"
        for name, lo, hi in BUCKETS:
            if (lo is None and late <= hi) or (lo is not None and lo <= late <= hi):
                key = name
                break
        buckets[key] += inv.due
        c = per_customer.setdefault(
            inv.customer_id,
            {
                "customer": str(inv.customer.public_id),
                "customer_name": inv.customer.name,
                "customer_code": inv.customer.customer_code,
                "due": ZERO,
                "invoices": 0,
                "oldest_days": late,
            },
        )
        c["due"] += inv.due
        c["invoices"] += 1
        c["oldest_days"] = max(c["oldest_days"], late)
    customers = sorted(per_customer.values(), key=lambda c: (-c["due"], c["customer_code"]))
    return {
        "as_of": as_of,
        "total": sum(buckets.values(), ZERO),
        "customers_count": len(customers),
        "buckets": dict(buckets),
        "customers": customers[:top],
    }
