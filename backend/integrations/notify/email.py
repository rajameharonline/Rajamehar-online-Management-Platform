from django.conf import settings
from django.core.mail import EmailMessage

from integrations.notify import DeliveryError


class EmailSender:
    channel = "email"

    def send(self, to: str, subject: str, body: str) -> str:
        msg = EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, [to])
        try:
            msg.send(fail_silently=False)
        except Exception as exc:  # smtplib/socket errors
            raise DeliveryError(f"{type(exc).__name__}: {exc}"[:300]) from exc
        return ""  # SMTP gives no provider message id
