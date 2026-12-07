"""Customer notifications (PRD §4.2 P0 "SMS/WhatsApp/ইমেইল নোটিফিকেশন"): invoice issued, payment
received, due reminder, overdue suspension.

Messages are only queued here (rows + an on-commit task); delivery, retries and the dead-letter
state are the existing `send_message` path. A channel is used only if its adapter is configured
in NOTIFICATION_CHANNELS and the customer has an address for it, so adding an SMS adapter later
turns SMS on without touching the callers. Each automatic message has a dedupe key, so a re-run
billing/reminder job never sends the same notice twice. Notification problems never break the
billing operation that triggered them."""

import logging
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.notifications.models import Message
from apps.notifications.templates import render
from integrations.notify import get_sender

log = logging.getLogger(__name__)

ADDRESS = {Message.Channel.EMAIL: "email", Message.Channel.SMS: "phone"}
METHOD_LABEL = {"cash": "ক্যাশ", "bank": "ব্যাংক", "bkash": "বিকাশ"}


def _money(value) -> str:
    return f"{Decimal(value):,.2f}"


def _date(d) -> str:
    return d.strftime("%d-%m-%Y") if d else ""


def _base_ctx(customer) -> dict:
    from apps.billing.selectors import current_balance

    return {
        "name": customer.name,
        "code": customer.customer_code,
        "balance": _money(max(current_balance(customer), Decimal("0"))),
        "company": settings.COMPANY.get("name", ""),
        "phone": settings.COMPANY.get("phone", ""),
    }


def notify_customer(customer, event: str, ctx: dict, dedupe_ref: str = "") -> int:
    """Queue `event` for every usable channel. `dedupe_ref` (e.g. the invoice pk) makes it
    once-only; pass "" for a deliberate staff resend. Returns messages queued."""
    if event not in settings.CUSTOMER_NOTIFY_EVENTS:
        return 0
    try:
        subject, body = render(event, **_base_ctx(customer), **ctx)
    except (KeyError, ValueError):
        log.exception("customer notification %s could not be rendered", event)
        return 0
    from apps.notifications.tasks import send_message_task

    queued = 0
    for channel in settings.CUSTOMER_NOTIFY_CHANNELS:
        to_addr = (getattr(customer, ADDRESS.get(channel, ""), "") or "").strip()
        if not to_addr or not get_sender(channel):
            continue
        key = f"{event}:{dedupe_ref}" if dedupe_ref else ""
        if key and Message.objects.filter(channel=channel, dedupe_key=key).exists():
            continue
        try:
            with transaction.atomic():
                msg = Message.objects.create(
                    customer=customer,
                    channel=channel,
                    template_code=event,
                    to_addr=to_addr,
                    subject=subject,
                    body=body,
                    dedupe_key=key,
                )
        except IntegrityError:  # a concurrent run queued it first
            continue
        transaction.on_commit(lambda pk=msg.pk: send_message_task.delay(pk))
        queued += 1
    return queued


def _invoice_ctx(invoice) -> dict:
    period = (
        f"{_date(invoice.period_start)} - {_date(invoice.period_end)}"
        if invoice.period_start
        else f"{invoice.period_month:%m-%Y}"
    )
    return {
        "invoice_no": invoice.invoice_no,
        "period": period,
        "total": _money(invoice.total),
        "due_date": _date(invoice.due_date),
    }


def invoice_issued(invoice) -> int:
    return notify_customer(
        invoice.customer, "invoice_issued", _invoice_ctx(invoice), str(invoice.pk)
    )


def resend_invoice_notice(invoice) -> int:
    """Staff resend: not de-duplicated (the customer asked for the bill again)."""
    return notify_customer(invoice.customer, "invoice_issued", _invoice_ctx(invoice))


def payment_received(payment) -> int:
    ctx = {
        "amount": _money(payment.amount),
        "method": METHOD_LABEL.get(payment.method, payment.method),
        "paid_at": timezone.localtime(payment.paid_at).strftime("%d-%m-%Y %H:%M"),
    }
    return notify_customer(payment.customer, "payment_received", ctx, str(payment.pk))


def suspended(connection, history_id) -> int:
    ctx = {"pppoe": connection.pppoe_username}
    return notify_customer(connection.customer, "suspended", ctx, str(history_id))


def send_due_reminders(today: date) -> int:
    """One reminder per open invoice, DUE_REMINDER_DAYS before its due date (catches up if the
    job missed a day, as long as the invoice is not yet past due)."""
    from apps.billing.models import Invoice

    days = settings.DUE_REMINDER_DAYS
    invoices = Invoice.objects.select_related("customer").filter(
        status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIAL],
        due_date__gte=today,
        due_date__lte=today + timedelta(days=days),
        customer__deleted_at__isnull=True,
    )
    queued = 0
    for inv in invoices:
        ctx = {
            "invoice_no": inv.invoice_no,
            "due": _money(inv.total - inv.paid_amount),
            "due_date": _date(inv.due_date),
        }
        queued += notify_customer(inv.customer, "due_reminder", ctx, str(inv.pk))
    return queued
