from celery import shared_task
from django.utils import timezone

from apps.notifications.customer import send_due_reminders
from apps.notifications.services import send_message
from integrations.notify import DeliveryError


@shared_task(
    autoretry_for=(DeliveryError,),
    retry_backoff=30,
    retry_backoff_max=900,
    retry_jitter=True,
    max_retries=5,
)
def send_message_task(message_id: int) -> None:
    send_message(message_id)


@shared_task
def send_due_reminders_task() -> int:
    return send_due_reminders(timezone.localdate())
