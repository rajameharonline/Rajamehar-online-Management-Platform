from apps.customers.models import Customer


def customers_queryset(search: str = "", status: str = "", zone: int | None = None):
    qs = Customer.objects.filter(deleted_at__isnull=True).order_by("id")
    if search:
        qs = (
            qs.filter(name__icontains=search)
            | qs.filter(phone__icontains=search)
            | qs.filter(customer_code__iexact=search)
        )
    if status:
        qs = qs.filter(status=status)
    if zone is not None:  # the zone and everything under it (a branch covers its POPs/areas)
        from apps.customers.zones import descendant_ids

        qs = qs.filter(zone_id__in=descendant_ids(zone))
    return qs
