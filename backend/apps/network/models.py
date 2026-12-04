"""Network devices and credential references (PRD §10.3). Secrets live in the vault, not here."""

from django.db import models

from common.models import PublicIdModel, SoftDeleteModel, TimeStampedModel


class CredentialRef(TimeStampedModel):
    class Kind(models.TextChoices):
        API = "api"
        SSH = "ssh"
        SNMP = "snmp"
        RADIUS = "radius"

    vault_key = models.CharField(max_length=100, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)


class Device(PublicIdModel, SoftDeleteModel, TimeStampedModel):
    class Type(models.TextChoices):
        MIKROTIK = "mikrotik"
        OLT = "olt"
        ROUTER = "router"
        SWITCH = "switch"

    type = models.CharField(max_length=10, choices=Type.choices)
    vendor = models.CharField(max_length=50, blank=True)
    model = models.CharField(max_length=50, blank=True)
    name = models.CharField(max_length=100)
    mgmt_ip = models.GenericIPAddressField(unique=True)
    api_port = models.PositiveIntegerField(default=8729)  # RouterOS API-SSL
    firmware = models.CharField(max_length=50, blank=True)
    zone = models.ForeignKey("customers.Zone", null=True, blank=True, on_delete=models.PROTECT)
    credential = models.ForeignKey(
        CredentialRef, null=True, blank=True, on_delete=models.PROTECT, related_name="devices"
    )
    radius_credential = models.ForeignKey(
        CredentialRef, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["type", "zone"])]

    def __str__(self) -> str:
        return self.name
