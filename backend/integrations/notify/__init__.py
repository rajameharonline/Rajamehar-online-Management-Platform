"""Notification channel adapters (PRD §11: SMS/email calls only here). One class per channel,
picked from settings.NOTIFICATION_CHANNELS, so an SMS provider can be added without app changes."""

from django.conf import settings
from django.utils.module_loading import import_string


class DeliveryError(Exception):
    """Transient send failure: safe to retry."""


def get_sender(channel: str):
    path = settings.NOTIFICATION_CHANNELS.get(channel)
    return import_string(path)() if path else None
