"""Audit helper: record who changed what. Never pass secrets in `detail`."""

from apps.core.models import AuditLog


def audit(
    user, action: str, entity: str, entity_id, detail: dict | None = None, result: str = "ok"
) -> AuditLog:
    return AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id),
        result=result,
        detail=detail or {},
    )
