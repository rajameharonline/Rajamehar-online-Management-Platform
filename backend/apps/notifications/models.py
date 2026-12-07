"""Outgoing notification log (PRD §10 notifications_message): every send attempt is tracked so
failures are visible (dead-letter = status failed after the last retry)."""

from django.db import models

from common.models import TimeStampedModel


class Message(TimeStampedModel):
    class Channel(models.TextChoices):
        EMAIL = "email"
        SMS = "sms"

    class Status(models.TextChoices):
        QUEUED = "queued"
        SENT = "sent"
        FAILED = "failed"

    customer = models.ForeignKey(
        "customers.Customer", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    recipient_user = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    channel = models.CharField(max_length=8, choices=Channel.choices)
    template_code = models.CharField(max_length=50)
    to_addr = models.CharField(max_length=254)
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.QUEUED)
    provider_msg_id = models.CharField(max_length=100, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.CharField(max_length=300, blank=True)
    # "<event>:<ref>" for automatic customer messages, so re-running a job never sends twice;
    # blank for staff-triggered resends and staff alerts
    dedupe_key = models.CharField(max_length=100, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["customer", "created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["channel", "dedupe_key"],
                condition=~models.Q(dedupe_key=""),
                name="uniq_message_dedupe",
            )
        ]
