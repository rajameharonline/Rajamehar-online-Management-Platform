"""Staff file uploads (customer documents, ticket attachments).

Files are identified by their first bytes, not by the client's name or Content-Type, and only
images/PDF are accepted. They are stored under a random name (the client's file name is kept for
display only) in MEDIA_ROOT, which is **never served directly**: downloads go through an
authenticated, role-checked view (`private_file_response`).
"""

import re
import uuid

from django.conf import settings
from django.http import FileResponse
from rest_framework import serializers

SIGNATURES = [
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"%PDF-", "application/pdf", "pdf"),
]


def _sniff(head: bytes):
    for magic, ctype, ext in SIGNATURES:
        if head.startswith(magic):
            return ctype, ext
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None


def clean_name(name: str) -> str:
    name = re.sub(r"[\x00-\x1f\\/:*?\"<>|]+", "_", (name or "").strip())
    return name[-150:] or "file"


def validate_upload(upload) -> dict:
    """Return {content_type, ext, size, original_name} or raise ValidationError."""
    limit = settings.UPLOAD_MAX_BYTES
    if upload.size > limit:
        raise serializers.ValidationError(f"file larger than {limit // (1024 * 1024)} MB")
    head = upload.read(16)
    upload.seek(0)
    sniffed = _sniff(head)
    if sniffed is None:
        raise serializers.ValidationError("only JPEG, PNG, WEBP images or PDF are allowed")
    return {
        "content_type": sniffed[0],
        "ext": sniffed[1],
        "size": upload.size,
        "original_name": clean_name(upload.name),
    }


def _random_path(prefix: str, instance, filename: str) -> str:
    """<prefix>/<yyyy>/<mm>/<uuid>.<ext>; the client's file name is never part of the path.
    Callers save with the sniffed extension as `filename`."""
    ext = filename.rsplit(".", 1)[-1] if "." in filename else "bin"
    return f"{prefix}/{instance.created_at:%Y/%m}/{uuid.uuid4().hex}.{ext}"


def customer_doc_path(instance, filename):
    return _random_path("customer-docs", instance, filename)


def ticket_file_path(instance, filename):
    return _random_path("ticket-files", instance, filename)


def private_file_response(field_file, original_name: str, content_type: str):
    resp = FileResponse(
        field_file.open("rb"), as_attachment=True, filename=original_name, content_type=content_type
    )
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Content-Security-Policy"] = "default-src 'none'"
    resp["Cache-Control"] = "private, no-store"
    return resp
