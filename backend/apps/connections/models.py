"""Internet connections, MACs and status history (PRD §10.3)."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.crypto import decrypt, encrypt
from common.mac import normalize_mac
from common.models import AppendOnlyModel, PublicIdModel, TimeStampedModel


class Connection(PublicIdModel, TimeStampedModel):
    class Type(models.TextChoices):
        PPPOE = "pppoe"
        HOTSPOT = "hotspot"
        STATIC = "static"
        ONU = "onu"

    class Status(models.TextChoices):
        PENDING = "pending"
        ACTIVE = "active"
        SUSPENDED = "suspended"
        DISCONNECTED = "disconnected"
        TERMINATED = "terminated"  # final: account closed, MACs/ONU released, never reopened

    class SyncStatus(models.TextChoices):
        PENDING = "pending"
        SYNCED = "synced"
        FAILED = "failed"

    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT, related_name="connections"
    )
    plan = models.ForeignKey("plans.Plan", on_delete=models.PROTECT)
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.PPPOE)
    pppoe_username = models.CharField(max_length=64, unique=True, null=True, blank=True)
    password_ref = models.TextField(blank=True)  # Fernet-encrypted PPPoE password, never plain
    static_ip = models.GenericIPAddressField(null=True, blank=True)
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    activated_at = models.DateTimeField(null=True, blank=True)
    billing_day = models.PositiveSmallIntegerField(default=1)
    nas = models.ForeignKey(
        "network.Device",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        help_text="MikroTik/NAS that terminates this PPPoE session",
    )
    sync_status = models.CharField(
        max_length=10, choices=SyncStatus.choices, default=SyncStatus.PENDING
    )
    sync_error = models.CharField(max_length=300, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    @property
    def pppoe_password(self) -> str:
        return decrypt(self.password_ref) if self.password_ref else ""

    def set_pppoe_password(self, plain: str) -> None:
        self.password_ref = encrypt(plain)


class ConnectionMac(TimeStampedModel):
    connection = models.ForeignKey(Connection, on_delete=models.CASCADE, related_name="macs")
    mac = models.CharField(max_length=17)
    is_active = models.BooleanField(default=True)
    first_seen = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["mac"], condition=models.Q(is_active=True), name="uniq_active_mac"
            )
        ]

    def save(self, *args, **kwargs):
        self.mac = normalize_mac(self.mac)
        super().save(*args, **kwargs)


class StatusHistory(AppendOnlyModel):
    connection = models.ForeignKey(Connection, on_delete=models.PROTECT, related_name="history")
    from_status = models.CharField(max_length=15)
    to_status = models.CharField(max_length=15)
    reason = models.CharField(max_length=200, blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(default=timezone.now)


class PlanChange(AppendOnlyModel):
    """One row per plan upgrade/downgrade with its pro-rata effect (PRD §4.1)."""

    connection = models.ForeignKey(
        Connection, on_delete=models.PROTECT, related_name="plan_changes"
    )
    from_plan = models.ForeignKey("plans.Plan", on_delete=models.PROTECT, related_name="+")
    to_plan = models.ForeignKey("plans.Plan", on_delete=models.PROTECT, related_name="+")
    changed_at = models.DateTimeField(default=timezone.now)
    days_remaining = models.PositiveSmallIntegerField(default=0)
    days_in_month = models.PositiveSmallIntegerField(default=0)
    # signed: > 0 charged on a pro-rata invoice, < 0 proposed as a credit note, 0 nothing billed
    prorata_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    invoice = models.ForeignKey(
        "billing.Invoice", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    adjustment = models.ForeignKey(
        "billing.Adjustment", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    reason = models.CharField(max_length=200)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
