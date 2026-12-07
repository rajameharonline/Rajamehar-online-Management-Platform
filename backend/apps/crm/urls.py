from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.crm.attachments import AttachmentDownloadView
from apps.crm.call_views import CallLogViewSet, CustomerTimelineView
from apps.crm.views import LeadViewSet, SlaPolicyViewSet, TicketCategoryViewSet, TicketViewSet
from apps.crm.work_order_views import WorkOrderViewSet

router = DefaultRouter()
router.register("tickets", TicketViewSet, basename="ticket")
router.register("work-orders", WorkOrderViewSet, basename="work-order")
router.register("calls", CallLogViewSet, basename="call")
router.register("leads", LeadViewSet, basename="lead")
router.register("categories", TicketCategoryViewSet, basename="ticket-category")
router.register("sla-policies", SlaPolicyViewSet, basename="sla-policy")
urlpatterns = [
    path("customers/<uuid:public_id>/timeline/", CustomerTimelineView.as_view()),
    path("attachments/<uuid:public_id>/download/", AttachmentDownloadView.as_view()),
] + router.urls
