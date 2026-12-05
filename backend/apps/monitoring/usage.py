"""Usage reports from `UsageDaily` (PRD §5.2 P0 traffic graph + top users). Read-only."""

import calendar
from datetime import date, timedelta

from django.db.models import F, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.monitoring.models import UsageDaily


def parse_month(value: str | None) -> date:
    """'YYYY-MM' -> first day of that month; default this month. Raises ValueError."""
    if not value:
        return timezone.localdate().replace(day=1)
    y, m = value.split("-")
    return date(int(y), int(m), 1)


def connection_usage(connection, month: date) -> dict:
    last = date(month.year, month.month, calendar.monthrange(month.year, month.month)[1])
    end = min(last, timezone.localdate())
    rows = {
        r.day: r
        for r in UsageDaily.objects.filter(connection=connection, day__gte=month, day__lte=last)
    }
    daily = []
    d = month
    while d <= end:
        r = rows.get(d)
        daily.append(
            {"day": d, "bytes_in": r.bytes_in if r else 0, "bytes_out": r.bytes_out if r else 0}
        )
        d += timedelta(days=1)
    since = (month.replace(day=1) - timedelta(days=330)).replace(day=1)
    monthly = list(
        UsageDaily.objects.filter(connection=connection, day__gte=since, day__lte=last)
        .annotate(month=TruncMonth("day"))
        .values("month")
        .annotate(bytes_in=Sum("bytes_in"), bytes_out=Sum("bytes_out"))
        .order_by("month")
    )
    return {
        "month": month,
        "bytes_in": sum(x["bytes_in"] for x in daily),
        "bytes_out": sum(x["bytes_out"] for x in daily),
        "daily": daily,
        "monthly": monthly,
    }


def top_users(month: date, limit: int = 20) -> list[dict]:
    last = date(month.year, month.month, calendar.monthrange(month.year, month.month)[1])
    rows = (
        UsageDaily.objects.filter(day__gte=month, day__lte=last)
        .values(
            "connection__public_id",
            "connection__pppoe_username",
            "connection__customer__name",
            "connection__plan__name",
        )
        .annotate(bytes_in=Sum("bytes_in"), bytes_out=Sum("bytes_out"))
        .annotate(total=F("bytes_in") + F("bytes_out"))
        .order_by("-total")[:limit]
    )
    return [
        {
            "connection": r["connection__public_id"],
            "pppoe_username": r["connection__pppoe_username"],
            "customer_name": r["connection__customer__name"],
            "plan_name": r["connection__plan__name"],
            "bytes_in": r["bytes_in"],
            "bytes_out": r["bytes_out"],
            "total": r["total"],
        }
        for r in rows
    ]
