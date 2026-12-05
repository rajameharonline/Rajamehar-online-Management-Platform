"""Customer self-pay links (PRD Phase 2 "customer self-pay bKash"). The token is a bearer secret
that only lets someone view one invoice's amount due and pay it through bKash. The amount is
always computed here, never taken from the client; settlement still goes through the verified
bKash Execute/Query flow (`apps.payments.bkash`)."""

import hashlib
import secrets
import uuid
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from apps.billing.models import Invoice
from apps.payments.bkash import start_checkout
from apps.payments.models import GatewayTxn, PayLink, Payment

OPEN_STATUSES = (Invoice.Status.ISSUED, Invoice.Status.PARTIAL)
# reuse an in-flight checkout instead of creating a second one on a double click / reload
REUSE_CHECKOUT_FOR = timedelta(minutes=10)


class PayLinkError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def amount_due(invoice: Invoice) -> Decimal:
    if invoice.status not in OPEN_STATUSES:
        return Decimal("0")
    return max(invoice.total - invoice.paid_amount, Decimal("0"))


def create_pay_link(invoice: Invoice, created_by) -> tuple[PayLink, str]:
    """Returns (link, url). The raw token exists only in the returned url."""
    if amount_due(invoice) <= 0:
        raise PayLinkError("not_payable", "ইনভয়েসটি পরিশোধযোগ্য নয়")
    token = secrets.token_urlsafe(16)  # 128 bits, 22 chars: short enough for an SMS
    link = PayLink.objects.create(
        invoice=invoice,
        token_hash=_hash(token),
        created_by=created_by,
        expires_at=timezone.now() + timedelta(days=settings.PAY_LINK_TTL_DAYS),
    )
    return link, f"{settings.PUBLIC_APP_URL.rstrip('/')}/pay/{token}"


def get_valid_link(token: str) -> PayLink:
    link = (
        PayLink.objects.select_related("invoice__customer")
        .filter(token_hash=_hash(token[:64]))
        .first()
    )
    if link is None:
        raise PayLinkError("not_found", "লিংকটি সঠিক নয়")
    if link.revoked_at or link.expires_at <= timezone.now():
        raise PayLinkError("expired", "লিংকের মেয়াদ শেষ বা বাতিল করা হয়েছে")
    return link


def revoke(link: PayLink) -> None:
    if not link.revoked_at:
        link.revoked_at = timezone.now()
        link.save(update_fields=["revoked_at", "updated_at"])


def start_link_checkout(link: PayLink) -> tuple[GatewayTxn, str]:
    """Start (or reuse) a bKash checkout for the invoice's current amount due."""
    invoice = Invoice.objects.get(pk=link.invoice_id)
    due = amount_due(invoice)
    if due <= 0:
        raise PayLinkError("not_payable", "ইনভয়েসটি ইতিমধ্যে পরিশোধিত")
    prefix = f"paylink:{link.pk}:"
    recent = (
        GatewayTxn.objects.filter(
            payment__idempotency_key__startswith=prefix,
            payment__status=Payment.Status.PENDING,
            status=GatewayTxn.Status.INITIATED,
            amount=due,
            created_at__gte=timezone.now() - REUSE_CHECKOUT_FOR,
        )
        .order_by("-created_at")
        .first()
    )
    txn = recent or start_checkout(invoice.customer, due, f"{prefix}{uuid.uuid4().hex}")
    url = txn.raw_response.get("create", {}).get("bkashURL")
    if not url:
        raise PayLinkError("unavailable", "bKash এখন পাওয়া যাচ্ছে না")
    PayLink.objects.filter(pk=link.pk).update(last_used_at=timezone.now())
    return txn, url
