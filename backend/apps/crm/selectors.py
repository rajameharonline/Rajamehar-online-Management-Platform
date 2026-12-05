from datetime import datetime, time, timedelta

from django.db import models
from django.utils import timezone

from apps.crm.models import CallLog, Lead, Ticket, WorkOrder
from common.permissions import ADMIN, NOC, SUPPORT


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


def is_field_only(user) -> bool:
    """A technician without an office role: restricted to their own work orders."""
    return not user.is_superuser and not user.roles.filter(name__in=[ADMIN, SUPPORT, NOC]).exists()


def work_orders_queryset(params, user):
    qs = WorkOrder.objects.select_related(
        "ticket", "lead", "customer", "connection", "onu", "technician", "created_by"
    ).order_by(models.F("scheduled_at").asc(nulls_last=True), "-created_at")
    if is_field_only(user):
        qs = qs.filter(technician=user)
    if params.get("status"):
        qs = qs.filter(status__in=params["status"].split(","))
    if params.get("open") in ("true", "1"):
        qs = qs.filter(status__in=["pending", "scheduled", "in_progress"])
    if params.get("technician") == "me":
        qs = qs.filter(technician=user)
    elif params.get("technician"):
        qs = qs.filter(technician__username=params["technician"])
    for key, field in (("ticket", "ticket__public_id"), ("customer", "customer__public_id")):
        if params.get(key):
            qs = qs.filter(**{field: params[key]})
    if params.get("lead", "").isdigit():
        qs = qs.filter(lead_id=int(params["lead"]))
    if params.get("kind"):
        qs = qs.filter(kind=params["kind"])
    if params.get("date"):
        try:
            day = datetime.strptime(params["date"], "%Y-%m-%d").date()
        except ValueError:
            return qs.none()
        start = timezone.make_aware(datetime.combine(day, time.min))
        qs = qs.filter(scheduled_at__gte=start, scheduled_at__lt=start + timedelta(days=1))
    return qs


def calls_queryset(params, user):
    """`?customer=<public_id>`; `?follow_up=due` = my open follow-ups due by the end of today."""
    qs = CallLog.objects.select_related("customer", "created_by").order_by("-created_at")
    if params.get("customer"):
        qs = qs.filter(customer__public_id=params["customer"])
    if params.get("follow_up") == "due":
        end = timezone.make_aware(datetime.combine(timezone.localdate(), time.max))
        qs = qs.filter(
            created_by=user, follow_up_done_at__isnull=True, follow_up_at__lte=end
        ).order_by("follow_up_at")
    return qs
