"""Invoices and append-only ledger (PRD §10.4). Financial rows are never updated/deleted."""

from django.db import models
from django.utils import timezone

from common.models import AppendOnlyModel, PublicIdModel, TimeStampedModel


class Invoice(PublicIdModel, TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft"
        ISSUED = "issued"
        PARTIAL = "partial"
        PAID = "paid"
        VOID = "void"

    class Kind(models.TextChoices):
        REGULAR = "regular"  # the one monthly bill per connection
        PRORATA = "prorata"  # extra charge for a mid-month plan upgrade

    invoice_no = models.CharField(max_length=30, unique=True)
    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT)
    connection = models.ForeignKey("connections.Connection", on_delete=models.PROTECT)
    period_month = models.DateField()  # cycle key: first day of the month the cycle starts in
    period_start = models.DateField(null=True, blank=True)  # cycle bounds (billing.cycles)
    period_end = models.DateField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    vat = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ISSUED)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.REGULAR)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["connection", "period_month"],
                condition=models.Q(kind="regular"),
                name="uniq_invoice_connection_month",
            )
        ]
        indexes = [models.Index(fields=["customer", "status"]), models.Index(fields=["due_date"])]


class InvoiceLine(AppendOnlyModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="lines")
    description = models.CharField(max_length=200)
    plan_price = models.ForeignKey("plans.PlanPrice", null=True, on_delete=models.PROTECT)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2)


class LedgerEntry(AppendOnlyModel):
    class Type(models.TextChoices):
        INVOICE = "invoice"
        PAYMENT = "payment"
        ADJUSTMENT = "adjustment"
        REFUND = "refund"

    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT)
    entry_type = models.CharField(max_length=12, choices=Type.choices)
    ref_table = models.CharField(max_length=50)
    ref_id = models.BigIntegerField()
    debit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    posted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["customer", "posted_at"])]


class Adjustment(PublicIdModel, TimeStampedModel):
    """Manual billing correction (PRD §10.4): a discount/credit_note/waiver credits the
    customer's balance, a late_fee debits it. Posts to the ledger only once approved."""

    class Kind(models.TextChoices):
        DISCOUNT = "discount"
        CREDIT_NOTE = "credit_note"
        LATE_FEE = "late_fee"
        WAIVER = "waiver"

    CREDIT_KINDS = {Kind.DISCOUNT, Kind.CREDIT_NOTE, Kind.WAIVER}

    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="adjustments")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    approved_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["customer", "created_at"])]
