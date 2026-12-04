from apps.customers.models import Customer


def customers_queryset(search: str = "", status: str = ""):
    qs = Customer.objects.filter(deleted_at__isnull=True).order_by("id")
    if search:
        qs = (
            qs.filter(name__icontains=search)
            | qs.filter(phone__icontains=search)
            | qs.filter(customer_code__iexact=search)
        )
    if status:
        qs = qs.filter(status=status)
    return qs
