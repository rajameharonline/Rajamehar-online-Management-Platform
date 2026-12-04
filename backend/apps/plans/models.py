"""Plans and price history (PRD §10.3)."""

from django.db import models

from common.models import SoftDeleteModel, TimeStampedModel


class Plan(SoftDeleteModel, TimeStampedModel):
    class BillingType(models.TextChoices):
        PREPAID = "prepaid"
        POSTPAID = "postpaid"

    name = models.CharField(max_length=100, unique=True)
    download_kbps = models.PositiveIntegerField()
    upload_kbps = models.PositiveIntegerField()
    billing_type = models.CharField(max_length=10, choices=BillingType.choices)
    validity_days = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)


class PlanPrice(TimeStampedModel):
    """Price history so old invoices stay reproducible."""

    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="prices")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    vat_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["plan", "effective_from"], name="uniq_plan_price_from")
        ]
