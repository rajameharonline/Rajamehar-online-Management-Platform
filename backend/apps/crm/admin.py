from django.contrib import admin

from apps.crm.models import (
    CallLog,
    Lead,
    SlaPolicy,
    Ticket,
    TicketAttachment,
    TicketCategory,
    TicketEvent,
    WorkOrder,
)
from common.admin import ReadOnlyAdminMixin


class TicketEventInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = TicketEvent
    extra = 0


@admin.register(TicketCategory)
class TicketCategoryAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(SlaPolicy)
class SlaPolicyAdmin(admin.ModelAdmin):
    list_display = ["category", "priority", "response_min", "resolve_min"]
    list_filter = ["category", "priority"]


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["ticket_no", "customer", "category", "priority", "status", "assigned_to"]
    search_fields = ["ticket_no", "customer__name", "customer__customer_code"]
    list_filter = ["status", "priority", "category"]
    readonly_fields = ["public_id", "ticket_no", "status", "sla_due_at", "opened_at", "closed_at"]
    inlines = [TicketEventInline]

    def has_delete_permission(self, request, obj=None):
        return False  # status/assignment change only via the API's actions


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "source", "status", "assigned_to", "converted_customer"]
    search_fields = ["name", "phone"]
    list_filter = ["status"]
    readonly_fields = ["status", "converted_customer"]


@admin.register(WorkOrder)
class WorkOrderAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Read-only: status changes only through the API actions (audited)."""

    list_display = ["wo_no", "kind", "status", "technician", "scheduled_at", "customer"]
    list_filter = ["kind", "status"]
    search_fields = ["wo_no", "customer__name", "customer__customer_code"]


@admin.register(CallLog)
class CallLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ["customer", "direction", "created_by", "created_at", "follow_up_at"]
    list_filter = ["direction"]


@admin.register(TicketAttachment)
class TicketAttachmentAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    exclude = ["file"]  # private file: download through the audited API
    list_display = ["ticket", "original_name", "size", "uploaded_by", "created_at"]
    list_select_related = ["ticket", "uploaded_by"]
