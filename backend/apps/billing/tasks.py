"""Celery jobs for billing. Task ids are deterministic per month so re-runs never duplicate."""

from datetime import date

from celery import shared_task
from django.utils import timezone

from apps.billing.services import generate_monthly_invoices


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def generate_monthly_invoices_task(self, month_iso: str | None = None) -> int:
    """Generate invoices for `month_iso` (YYYY-MM-DD); default current month. Idempotent."""
    month = date.fromisoformat(month_iso) if month_iso else timezone.localdate().replace(day=1)
    return generate_monthly_invoices(month)
