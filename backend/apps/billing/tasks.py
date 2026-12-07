"""Celery jobs for billing. Task ids are deterministic per month so re-runs never duplicate."""

from datetime import date

from celery import shared_task
from django.utils import timezone

from apps.billing.services import generate_due_invoices


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def generate_monthly_invoices_task(self, day_iso: str | None = None) -> int:
    """Daily (name kept for the beat schedule): invoices for every cycle due on `day_iso`
    (YYYY-MM-DD, default today). Idempotent."""
    day = date.fromisoformat(day_iso) if day_iso else timezone.localdate()
    return generate_due_invoices(day)
