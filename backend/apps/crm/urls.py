from rest_framework.routers import DefaultRouter

from apps.crm.views import LeadViewSet, SlaPolicyViewSet, TicketCategoryViewSet, TicketViewSet

router = DefaultRouter()
router.register("tickets", TicketViewSet, basename="ticket")
router.register("leads", LeadViewSet, basename="lead")
router.register("categories", TicketCategoryViewSet, basename="ticket-category")
router.register("sla-policies", SlaPolicyViewSet, basename="sla-policy")
urlpatterns = router.urls
