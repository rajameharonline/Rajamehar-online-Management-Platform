"""Monitoring (PRD §5.2, §10 monitoring_radius_session)."""

from django.db import models

from common.models import TimeStampedModel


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
    mac_mismatch = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["acct_session_id", "nas_ip"], name="uniq_session_nas")
        ]
        indexes = [
            models.Index(fields=["connection", "-started_at"]),
            models.Index(fields=["mac_mismatch", "-started_at"]),
        ]
