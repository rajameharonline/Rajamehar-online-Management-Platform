"""Monitoring (PRD §5.2, §10 monitoring_radius_session)."""

from django.db import models

from common.models import AppendOnlyModel, TimeStampedModel


class DeviceHealth(models.Model):
    """Latest probe state per device (one row, updated every check)."""

    class Status(models.TextChoices):
        UNKNOWN = "unknown"
        UP = "up"
        DOWN = "down"

    device = models.OneToOneField("network.Device", on_delete=models.CASCADE, related_name="health")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.UNKNOWN)
    consecutive_failures = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    last_error = models.CharField(max_length=200, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)


class DeviceStatusLog(AppendOnlyModel):
    """PRD §10 monitoring_device_status_log. Only status transitions are stored (not every 30 s
    check) so the table stays small until partitioning (Phase 4) exists."""

    device = models.ForeignKey("network.Device", on_delete=models.PROTECT, related_name="+")
    checked_at = models.DateTimeField()
    is_up = models.BooleanField()
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        indexes = [models.Index(fields=["device", "-checked_at"])]


class Alert(models.Model):
    """PRD §10 monitoring_alert. At most one open alert per (device, kind)."""

    class Kind(models.TextChoices):
        DEVICE_DOWN = "device_down"
        ONU_LOW_SIGNAL = "onu_low_signal"
        PON_OUTAGE = "pon_outage"

    class Severity(models.TextChoices):
        WARNING = "warning"
        CRITICAL = "critical"

    device = models.ForeignKey("network.Device", on_delete=models.PROTECT, related_name="alerts")
    onu = models.ForeignKey(
        "network.Onu", null=True, blank=True, on_delete=models.PROTECT, related_name="alerts"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    message = models.CharField(max_length=300)
    opened_at = models.DateTimeField()
    resolved_at = models.DateTimeField(null=True, blank=True)
    ack_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    ack_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["device", "kind"],
                condition=models.Q(resolved_at__isnull=True, onu__isnull=True),
                name="uniq_open_alert",
            ),
            models.UniqueConstraint(
                fields=["onu", "kind"],
                condition=models.Q(resolved_at__isnull=True, onu__isnull=False),
                name="uniq_open_onu_alert",
            ),
        ]
        indexes = [
            models.Index(
                fields=["-opened_at"],
                condition=models.Q(resolved_at__isnull=True),
                name="alert_open_idx",
            )
        ]


class OnuSignalLog(AppendOnlyModel):
    """PRD §10 monitoring_onu_signal_log. Deviation (like DeviceStatusLog): one sample per ONU at
    most every ONU_SIGNAL_LOG_MINUTES plus every status change, not every poll — ~10k ONUs polled
    every 5 min would be ~3M rows/day before Phase 4 partitioning exists."""

    onu = models.ForeignKey("network.Onu", on_delete=models.PROTECT, related_name="signal_logs")
    sampled_at = models.DateTimeField()
    rx_power_dbm = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    tx_power_dbm = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    status = models.CharField(max_length=10)

    class Meta:
        indexes = [models.Index(fields=["onu", "-sampled_at"])]


class Incident(models.Model):
    """PRD §10 monitoring_incident: a PON outage — most ONUs that were online on one port went
    offline in the same poll. `baseline_online` (not in the PRD table) is how many were online
    just before, used to decide when it's over. One open incident per port."""

    device = models.ForeignKey("network.Device", on_delete=models.PROTECT, related_name="+")
    olt_port = models.ForeignKey(
        "network.OltPort", on_delete=models.PROTECT, related_name="incidents"
    )
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    affected_count = models.PositiveIntegerField()
    baseline_online = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["olt_port"],
                condition=models.Q(ended_at__isnull=True),
                name="uniq_open_incident_port",
            )
        ]
        indexes = [models.Index(fields=["-started_at"])]


class IncidentConnection(models.Model):
    """PRD §10 monitoring_incident_connection: connections behind the ONUs that dropped."""

    incident = models.ForeignKey(Incident, on_delete=models.PROTECT, related_name="connections")
    connection = models.ForeignKey(
        "connections.Connection", on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["incident", "connection"], name="uniq_incident_conn")
        ]


class RadiusSession(TimeStampedModel):
    """One PPPoE session, synced from FreeRADIUS radacct. `mac_mismatch` flags a session whose
    MAC differs from every active MAC registered on the connection (possible sharing/clone)."""

    connection = models.ForeignKey(
        "connections.Connection", on_delete=models.PROTECT, related_name="sessions"
    )
    acct_session_id = models.CharField(max_length=64)
    nas_ip = models.GenericIPAddressField()
    framed_ip = models.GenericIPAddressField(null=True, blank=True)
    mac = models.CharField(max_length=17, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    stopped_at = models.DateTimeField(null=True, blank=True)
    bytes_in = models.BigIntegerField(default=0)
    bytes_out = models.BigIntegerField(default=0)
    terminate_cause = models.CharField(max_length=32, blank=True)
    # NAS Interim-Update time: an open session without recent updates lost its Stop packet
    last_update_at = models.DateTimeField(null=True, blank=True)
    mac_mismatch = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["acct_session_id", "nas_ip"], name="uniq_session_nas")
        ]
        indexes = [
            models.Index(fields=["connection", "-started_at"]),
            models.Index(fields=["mac_mismatch", "-started_at"]),
        ]


class ConnectionStatusLog(AppendOnlyModel):
    """Live-status transitions per connection (online/offline/unknown), written by
    `services.record_connection_status`. Only changes are stored. The basis for measuring a single
    customer's downtime (offline intervals), which PON incidents alone can't show."""

    class Status(models.TextChoices):
        ONLINE = "online"
        OFFLINE = "offline"
        UNKNOWN = "unknown"

    connection = models.ForeignKey(
        "connections.Connection", on_delete=models.PROTECT, related_name="status_log"
    )
    status = models.CharField(max_length=8, choices=Status.choices)
    changed_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["connection", "-changed_at"]),
            models.Index(fields=["changed_at"]),
        ]


class UsageDaily(models.Model):
    """PRD §5.2 P0 "মাসিক ইউজেজ ও ট্রাফিক গ্রাফ (RADIUS accounting থেকে), টোপ ইউজার".
    Traffic per connection per Asia/Dhaka day, accumulated by `sync_radius_sessions` from the
    growth of each session's RADIUS octet counters between syncs (so a long session is spread over
    the days it was actually used). `bytes_in` = customer upload (acctinputoctets), `bytes_out` =
    customer download (acctoutputoctets)."""

    connection = models.ForeignKey(
        "connections.Connection", on_delete=models.PROTECT, related_name="usage"
    )
    day = models.DateField()
    bytes_in = models.BigIntegerField(default=0)
    bytes_out = models.BigIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["connection", "day"], name="uniq_usage_day")]
        indexes = [models.Index(fields=["day"])]
