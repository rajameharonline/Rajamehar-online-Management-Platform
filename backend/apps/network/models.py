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

    class PollingMethod(models.TextChoices):
        SNMP = "snmp"
        CLI = "cli"
        API = "api"

    # set by the OLT capability probe (PRD §5.2): which adapter can read this device
    polling_method = models.CharField(max_length=10, choices=PollingMethod.choices, blank=True)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["type", "zone"])]

    def __str__(self) -> str:
        return self.name


class OltPort(models.Model):
    """PRD §10 network_olt_port. Created by the OLT poller as ports report ONUs."""

    class PortType(models.TextChoices):
        PON = "pon"
        UPLINK = "uplink"

    device = models.ForeignKey(Device, on_delete=models.PROTECT, related_name="olt_ports")
    port_no = models.PositiveIntegerField()
    port_type = models.CharField(max_length=10, choices=PortType.choices, default=PortType.PON)
    max_onu = models.PositiveIntegerField(default=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["device", "port_no"], name="uniq_olt_port")]
        ordering = ["device_id", "port_no"]

    def __str__(self) -> str:
        return f"{self.device.name} PON{self.port_no}"


class Onu(PublicIdModel, TimeStampedModel):
    """PRD §10 network_onu. Identified by serial; `olt_port`/`onu_index` follow where the OLT last
    reported it (null = not currently seen on any port). `status` is `unknown` whenever the last
    poll of its OLT failed: we never guess online/offline (PRD §5.3)."""

    class Status(models.TextChoices):
        UNKNOWN = "unknown"
        ONLINE = "online"
        OFFLINE = "offline"

    connection = models.ForeignKey(
        "connections.Connection",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="onus",
    )
    olt_port = models.ForeignKey(
        OltPort, null=True, blank=True, on_delete=models.PROTECT, related_name="onus"
    )
    onu_index = models.PositiveIntegerField(null=True, blank=True)
    serial = models.CharField(max_length=64, unique=True)
    mac = models.CharField(max_length=17, blank=True)
    model = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNKNOWN)
    rx_power_dbm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    tx_power_dbm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    registered_at = models.DateTimeField(null=True, blank=True)
    last_polled_at = models.DateTimeField(null=True, blank=True)
    last_logged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["olt_port", "onu_index"], name="uniq_onu_position")
        ]
        indexes = [models.Index(fields=["status"]), models.Index(fields=["mac"])]

    def __str__(self) -> str:
        return self.serial
