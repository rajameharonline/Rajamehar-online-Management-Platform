from django.db import models

from apps.crm.models import Lead, Ticket


def leads_queryset(search: str = "", status: str = ""):
    qs = Lead.objects.select_related("zone", "assigned_to").order_by("-created_at")
    if search:
        qs = qs.filter(models.Q(name__icontains=search) | models.Q(phone__icontains=search))
    if status:
        qs = qs.filter(status=status)
    return qs


def tickets_queryset(
    status: str = "", priority: str = "", assigned_to: str = "", customer: str = ""
):
    qs = Ticket.objects.select_related("customer", "category").order_by("-opened_at")
    if status:
        qs = qs.filter(status=status)
    if priority:
        qs = qs.filter(priority=priority)
    if assigned_to:
        qs = qs.filter(assigned_to_id=assigned_to)
    if customer:
        qs = qs.filter(customer__public_id=customer)
    return qs
