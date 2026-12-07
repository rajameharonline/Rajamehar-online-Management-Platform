"""Customers, zones, resellers (PRD §10.3)."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import PublicIdModel, SoftDeleteModel, TimeStampedModel
from common.uploads import customer_doc_path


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
    # WGS84 location of the installation (PRD §4.1 "জিও-লোকেশন")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["zone", "status"])]


class CustomerDocument(PublicIdModel, SoftDeleteModel):
    """NID scan, photo, agreement... (PRD §4.1 "অ্যাসেট/ডকুমেন্ট আপলোড"). Private file."""

    class Kind(models.TextChoices):
        NID = "nid"
        PHOTO = "photo"
        AGREEMENT = "agreement"
        OTHER = "other"

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="documents")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.OTHER)
    file = models.FileField(upload_to=customer_doc_path, max_length=200)
    original_name = models.CharField(max_length=150)
    content_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    note = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(default=timezone.now)
