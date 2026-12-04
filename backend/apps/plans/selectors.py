from django.db.models import Q

from apps.plans.models import PlanPrice


def price_on(plan, day):
    return (
        PlanPrice.objects.filter(plan=plan, effective_from__lte=day)
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=day))
        .order_by("-effective_from")
        .first()
    )
