from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.customers.models import Customer
from apps.payments.serializers import PaymentCreateSerializer, PaymentSerializer
from apps.payments.services import record_payment
from common.permissions import ADMIN, BILLING, HasRole


class PaymentCreateView(APIView):
    """Manual (cash/bank) payment. Idempotency-Key header is mandatory."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    @extend_schema(request=PaymentCreateSerializer, responses={201: PaymentSerializer})
    def post(self, request):
        key = request.headers.get("Idempotency-Key")
        if not key:
            return Response({"detail": "Idempotency-Key header required"}, status=400)
        ser = PaymentCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        customer = get_object_or_404(
            Customer, public_id=ser.validated_data["customer"], deleted_at__isnull=True
        )
        payment = record_payment(
            customer,
            ser.validated_data["amount"],
            ser.validated_data["method"],
            received_by=request.user,
            idempotency_key=f"{request.user.pk}:{key}",
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)
