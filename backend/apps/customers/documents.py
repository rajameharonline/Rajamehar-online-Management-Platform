"""Customer document uploads. Files are private; see common.uploads."""

from django.db import transaction
from django.utils import timezone

from apps.customers.models import CustomerDocument
from common.uploads import validate_upload


@transaction.atomic
def add_document(customer, upload, kind: str, note: str, by) -> CustomerDocument:
    meta = validate_upload(upload)
    doc = CustomerDocument(
        customer=customer,
        kind=kind,
        note=note,
        original_name=meta["original_name"],
        content_type=meta["content_type"],
        size=meta["size"],
        uploaded_by=by,
    )
    doc.file.save(f"upload.{meta['ext']}", upload, save=False)
    doc.save()
    return doc


def remove_document(doc: CustomerDocument) -> None:
    """Soft delete: the row and the file stay (audit trail); it just disappears from lists."""
    doc.deleted_at = timezone.now()
    doc.save(update_fields=["deleted_at"])
