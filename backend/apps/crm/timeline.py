"""Client timeline (PRD §4.3 P1 "ক্লায়েন্ট টাইমলাইন (বিল, পেমেন্ট, টিকেট, কল, SMS)").

Read-only merge of one customer's history across apps, newest first. Each source is queried with
its own index (customer + time) and capped at `limit`, so the cost is bounded however long the
history is; paging is by `before` (exclusive timestamp). No secrets or internal ids leak: links use
public ids, and message bodies are not included (only channel + subject/template)."""

from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal


@dataclass
class Item:
    at: datetime
    kind: str  # invoice, payment, adjustment, ticket_open, ticket_close, work_order, ...
    title: str
    detail: str = ""
    amount: Decimal | None = None
    link: str = ""  # frontend route, "" when there is no page for it


def customer_timeline(customer, before: datetime | None = None, limit: int = 100) -> list[dict]:
    from apps.billing.models import Adjustment, Invoice
    from apps.connections.models import StatusHistory
    from apps.crm.models import CallLog, Ticket, WorkOrder
    from apps.notifications.models import Message
    from apps.payments.models import Payment

    def win(qs, field):
        if before is not None:
            qs = qs.filter(**{f"{field}__lt": before})
        return qs.order_by(f"-{field}")[:limit]

    items: list[Item] = []
    for inv in win(Invoice.objects.filter(customer=customer), "created_at"):
        items.append(
            Item(
                inv.created_at,
                "invoice",
                f"বিল {inv.invoice_no}",
                inv.status,
                inv.total,
                f"/invoices/{inv.public_id}",
            )
        )
    pays = Payment.objects.filter(customer=customer, status=Payment.Status.SUCCESS)
    for p in win(pays, "paid_at"):
        items.append(
            Item(p.paid_at, "payment", "পেমেন্ট", p.method, p.amount, f"/payments/{p.public_id}")
        )
    adjs = Adjustment.objects.filter(customer=customer).select_related("invoice")
    for a in win(adjs, "created_at"):
        state = "অনুমোদিত" if a.approved_at else "অনুমোদনের অপেক্ষায়"
        items.append(
            Item(
                a.created_at,
                "adjustment",
                f"সমন্বয় ({a.kind})",
                f"{state} — {a.reason}"[:200],
                a.amount,
                f"/invoices/{a.invoice.public_id}",
            )
        )
    tickets = Ticket.objects.filter(customer=customer).select_related("category")
    for t in win(tickets, "opened_at"):
        items.append(
            Item(
                t.opened_at,
                "ticket_open",
                f"টিকেট {t.ticket_no}",
                f"{t.category.name} · {t.priority}",
                None,
                f"/tickets/{t.public_id}",
            )
        )
    for t in win(tickets.filter(closed_at__isnull=False), "closed_at"):
        items.append(
            Item(
                t.closed_at,
                "ticket_close",
                f"টিকেট {t.ticket_no} বন্ধ",
                t.status,
                None,
                f"/tickets/{t.public_id}",
            )
        )
    for w in win(WorkOrder.objects.filter(customer=customer), "created_at"):
        detail = w.status + (f" · {w.technician.username}" if w.technician_id else "")
        items.append(
            Item(
                w.created_at,
                "work_order",
                f"ওয়ার্ক অর্ডার {w.wo_no} ({w.kind})",
                detail,
                None,
                f"/work-orders/{w.public_id}",
            )
        )
    hist = StatusHistory.objects.filter(connection__customer=customer).select_related("connection")
    for h in win(hist, "changed_at"):
        items.append(
            Item(
                h.changed_at,
                "status",
                f"সংযোগ {h.connection.pppoe_username or ''}".strip(),
                f"{h.from_status} → {h.to_status}" + (f": {h.reason}" if h.reason else ""),
                None,
                f"/connections/{h.connection.public_id}",
            )
        )
    for c in win(
        CallLog.objects.filter(customer=customer).select_related("created_by"), "created_at"
    ):
        title = "ইনকামিং কল" if c.direction == CallLog.Direction.INBOUND else "আউটগোয়িং কল"
        items.append(
            Item(c.created_at, "call", f"{title} · {c.created_by.username}", c.summary[:300])
        )
    msgs = Message.objects.filter(customer=customer, status=Message.Status.SENT)
    for m in win(msgs, "sent_at"):
        items.append(
            Item(m.sent_at, "message", f"{m.channel.upper()} পাঠানো", m.subject or m.template_code)
        )

    items.sort(key=lambda i: i.at, reverse=True)
    return [asdict(i) for i in items[:limit]]
