"""Accounting (PRD §4.2 P1): expenses, daily cash closing. Reports are computed (reports.py).

Financial rows are never edited or deleted: an expense entered by mistake is voided (once, with a
reason; voided expenses drop out of every total) and a cash closing is append-only."""

from django.conf import settings
from django.db import models

from common.models import AppendOnlyModel, PublicIdModel, TimeStampedModel


class ExpenseCategory(models.Model):
    name = models.CharField(max_length=60, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class Expense(PublicIdModel, TimeStampedModel):
    class PaidVia(models.TextChoices):
        CASH = "cash"
        BANK = "bank"
        BKASH = "bkash"

    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_on = models.DateField()
    paid_via = models.CharField(max_length=8, choices=PaidVia.choices)
    vendor = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    void_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["spent_on"]),
            models.Index(fields=["created_by", "spent_on"]),
        ]


class CashClosing(AppendOnlyModel):
    """End-of-day cash count for one cashier: expected = cash payments they received − cash
    expenses they entered that day (Asia/Dhaka); `difference` = counted − expected."""

    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    business_date = models.DateField()
    cash_received = models.DecimalField(max_digits=12, decimal_places=2)
    cash_expenses = models.DecimalField(max_digits=12, decimal_places=2)
    expected_cash = models.DecimalField(max_digits=12, decimal_places=2)
    counted_cash = models.DecimalField(max_digits=12, decimal_places=2)
    difference = models.DecimalField(max_digits=12, decimal_places=2)
    payments_count = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    closed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cashier", "business_date"], name="uniq_cash_closing")
        ]
