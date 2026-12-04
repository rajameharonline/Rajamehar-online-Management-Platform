"""Audit log (PRD §10.5): who did what, on which entity/device, and the result."""

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone

from common.models import AppendOnlyModel


class AuditLog(AppendOnlyModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    action = models.CharField(max_length=50)
    entity = models.CharField(max_length=50)
    entity_id = models.CharField(max_length=64)
    result = models.CharField(max_length=10, default="ok")  # ok / error
    detail = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)  # never secrets
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
