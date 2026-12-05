from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.notifications.models import Message
from apps.notifications.templates import render
from integrations.notify import DeliveryError, get_sender

ALERT_ROLES = ["admin", "noc"]


def _fmt(dt) -> str:
    return timezone.localtime(dt).strftime("%Y-%m-%d %H:%M") if dt else ""


def notify_alert(alert, event: str) -> int:
    """Email every active admin/noc staff member with an email address about an alert
    opening/resolving. Returns messages queued. Sending happens after commit, in a task."""
    if not get_sender(Message.Channel.EMAIL):
        return 0
    subject, body = render(
        f"alert_{event}",
        device=alert.device.name,
        ip=alert.device.mgmt_ip,
        message=alert.message,
        opened_at=_fmt(alert.opened_at),
        resolved_at=_fmt(alert.resolved_at),
    )
    users = (
        User.objects.filter(is_active=True)
        .exclude(email="")
        .filter(roles__name__in=ALERT_ROLES)
        .distinct()
    )
    messages = [
        Message.objects.create(
            recipient_user=u,
            channel=Message.Channel.EMAIL,
            template_code=f"alert_{event}",
            to_addr=u.email,
            subject=subject,
            body=body,
        )
        for u in users
    ]
    from apps.notifications.tasks import send_message_task

    for m in messages:
        transaction.on_commit(lambda pk=m.pk: send_message_task.delay(pk))
    return len(messages)


def send_message(message_id: int) -> None:
    """Idempotent: a message already sent is skipped. Raises DeliveryError so the task retries."""
    with transaction.atomic():
        msg = Message.objects.select_for_update().get(pk=message_id)
        if msg.status == Message.Status.SENT:
            return
        msg.attempts += 1
        msg.save(update_fields=["attempts", "updated_at"])
    sender = get_sender(msg.channel)
    try:
        if sender is None:
            raise DeliveryError(f"channel {msg.channel} not configured")
        provider_id = sender.send(msg.to_addr, msg.subject, msg.body)
    except DeliveryError as exc:
        Message.objects.filter(pk=msg.pk).update(status=Message.Status.FAILED, error=str(exc)[:300])
        raise
    Message.objects.filter(pk=msg.pk).update(
        status=Message.Status.SENT, provider_msg_id=provider_id, sent_at=timezone.now(), error=""
    )
