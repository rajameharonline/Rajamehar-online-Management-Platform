"""Customers, zones, resellers (PRD §10.3)."""

from django.db import models

from common.models import PublicIdModel, SoftDeleteModel, TimeStampedModel


class Zone(TimeStampedModel):
    class Type(models.TextChoices):
        BRANCH = "branch"
        POP = "pop"
        AREA = "area"

    name = models.CharField(max_length=100)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)
    type = models.CharField(max_length=10, choices=Type.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["parent", "name"], name="uniq_zone_parent_name")
        ]


class Reseller(TimeStampedModel):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    commission_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)
    wallet_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)


class Customer(PublicIdModel, SoftDeleteModel, TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active"
        SUSPENDED = "suspended"
        DISCONNECTED = "disconnected"

    customer_code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, db_index=True)
    email = models.EmailField(blank=True)
    nid_enc = models.TextField(blank=True)  # encrypted at service layer; never plain
    address = models.TextField(blank=True)
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT)
    reseller = models.ForeignKey(Reseller, null=True, blank=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    joined_at = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["zone", "status"])]
