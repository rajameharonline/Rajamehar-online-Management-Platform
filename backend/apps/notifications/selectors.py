from apps.notifications.models import Message


def messages_queryset(params) -> "Message.objects":
    qs = Message.objects.select_related("customer").order_by("-created_at", "-id")
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("channel"):
        qs = qs.filter(channel=params["channel"])
    if params.get("template"):
        qs = qs.filter(template_code=params["template"])
    if params.get("customer"):
        qs = qs.filter(customer__public_id=params["customer"])
    if params.get("audience") == "customer":
        qs = qs.filter(customer__isnull=False)
    if params.get("search"):
        qs = qs.filter(to_addr__icontains=params["search"])
    return qs
