"""Ticket attachments (PRD §4.3). Private files (common.uploads); never deleted."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.services import audit
from apps.crm.models import TicketAttachment, TicketEvent
from common.permissions import ADMIN, BILLING, NOC, SUPPORT, HasRole
from common.uploads import private_file_response, validate_upload

ROLES = [ADMIN, BILLING, SUPPORT, NOC]  # same as the ticket API


class AttachmentSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    uploaded_by = serializers.CharField(source="uploaded_by.username", read_only=True)

    class Meta:
        model = TicketAttachment
        fields = ["id", "original_name", "content_type", "size", "uploaded_by", "created_at"]


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


@transaction.atomic
def add_attachment(ticket, upload, by) -> TicketAttachment:
    meta = validate_upload(upload)
    att = TicketAttachment(
        ticket=ticket,
        original_name=meta["original_name"],
        content_type=meta["content_type"],
        size=meta["size"],
        uploaded_by=by,
    )
    att.file.save(f"upload.{meta['ext']}", upload, save=False)
    att.save()
    # shows up in the ticket timeline like any note
    TicketEvent.objects.create(
        ticket=ticket,
        actor=by,
        event_type=TicketEvent.Type.COMMENT,
        body=f"ফাইল যুক্ত: {att.original_name}",
    )
    return att


class AttachmentDownloadView(APIView):
    permission_classes = [IsAuthenticated, HasRole]
    allowed_roles = ROLES

    @extend_schema(responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    def get(self, request, public_id):
        att = get_object_or_404(TicketAttachment, public_id=public_id)
        audit(request.user, "download", "ticket_attachment", att.public_id, {})
        return private_file_response(att.file, att.original_name, att.content_type)
