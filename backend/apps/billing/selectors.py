"""Read-only billing queries."""

from decimal import Decimal

from apps.billing.models import LedgerEntry


def current_balance(customer) -> Decimal:
    last = LedgerEntry.objects.filter(customer=customer).order_by("-id").first()
    return last.balance_after if last else Decimal("0")
