"""Payments and allocations (PRD §10.4)."""

from django.conf import settings
from django.db import models

from common.models import PublicIdModel, TimeStampedModel


class Payment(PublicIdModel, TimeStampedModel):
    class Method(models.TextChoices):
        CASH = "cash"
        BKASH = "bkash"
        NAGAD = "nagad"
        BANK = "bank"
        WALLET = "wallet"

    class Status(models.TextChoices):
        PENDING = "pending"
        SUCCESS = "success"
        FAILED = "failed"
        REFUNDED = "refunded"

    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT)
    method = models.CharField(max_length=10, choices=Method.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=200, blank=True)
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["customer", "paid_at"])]


class Allocation(TimeStampedModel):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="allocations")
    invoice = models.ForeignKey("billing.Invoice", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["payment", "invoice"], name="uniq_alloc")]


class GatewayTxn(TimeStampedModel):
    """One bKash checkout attempt (PRD §10.4). Raw payloads never hold secrets."""

    class Status(models.TextChoices):
        INITIATED = "initiated"
        COMPLETED = "completed"
        FAILED = "failed"
        CANCELLED = "cancelled"
        UNKNOWN = "unknown"  # execute timed out; resolved by query job

    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, related_name="gateway_txn")
    gateway = models.CharField(max_length=10, default="bkash")
    bkash_payment_id = models.CharField(max_length=64, unique=True, null=True, blank=True)
    trx_id = models.CharField(max_length=64, null=True, blank=True)
    merchant_invoice_no = models.CharField(max_length=64, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.INITIATED)
    raw_request = models.JSONField(default=dict, blank=True)
    raw_response = models.JSONField(default=dict, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["gateway", "trx_id"],
                condition=models.Q(trx_id__isnull=False),
                name="uniq_gateway_trx",
            )
        ]
        indexes = [models.Index(fields=["status", "created_at"])]


class PayLink(PublicIdModel, TimeStampedModel):
    """Customer self-pay link for one invoice (no customer login). Only the SHA-256 of the token
    is stored; the raw token is shown to staff once, at creation."""

    invoice = models.ForeignKey("billing.Invoice", on_delete=models.PROTECT, related_name="+")
    token_hash = models.CharField(max_length=64, unique=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["invoice", "-created_at"])]
