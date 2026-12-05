from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.services import audit
from apps.customers.models import Customer
from apps.payments.bkash import handle_callback, start_checkout
from apps.payments.models import Payment
from apps.payments.serializers import (
    BkashCreateResponseSerializer,
    BkashCreateSerializer,
    PaymentCreateSerializer,
    PaymentDetailSerializer,
    PaymentSerializer,
)
from apps.payments.services import record_payment
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole
from integrations.bkash.client import BkashError, BkashTimeout


class PaymentCreateView(APIView):
    """Manual (cash/bank) payment creation, and a read-only list for the payments page.
    Idempotency-Key header is mandatory for POST."""

    permission_classes = [HasRole]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    @property
    def allowed_roles(self):
        return [ADMIN, BILLING, SUPPORT] if self.request.method == "GET" else [ADMIN, BILLING]

    @extend_schema(responses={200: PaymentSerializer(many=True)})
    def get(self, request):
        qs = Payment.objects.select_related("customer").order_by("-created_at")
        customer = request.query_params.get("customer")
        if customer:
            qs = qs.filter(customer__public_id=customer)
        paginator = PageNumberPagination()
        paginator.page_size = 25
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(PaymentSerializer(page, many=True).data)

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
        audit(
            request.user,
            "create",
            "payment",
            payment.public_id,
            {
                "amount": str(payment.amount),
                "method": payment.method,
                "customer": str(customer.public_id),
            },
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PaymentDetailView(APIView):
    """Read-only detail: a payment plus which invoices it was allocated to."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]

    @extend_schema(responses={200: PaymentDetailSerializer})
    def get(self, request, public_id):
        payment = get_object_or_404(
            Payment.objects.select_related("customer", "received_by").prefetch_related(
                "allocations__invoice"
            ),
            public_id=public_id,
        )
        return Response(PaymentDetailSerializer(payment).data)


class BkashCreateView(APIView):
    """Start a bKash checkout; the client opens the returned bkash_url."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    @extend_schema(request=BkashCreateSerializer, responses={201: BkashCreateResponseSerializer})
    def post(self, request):
        key = request.headers.get("Idempotency-Key")
        if not key:
            return Response({"detail": "Idempotency-Key header required"}, status=400)
        ser = BkashCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        customer = get_object_or_404(
            Customer, public_id=ser.validated_data["customer"], deleted_at__isnull=True
        )
        try:
            txn = start_checkout(
                customer, ser.validated_data["amount"], f"{request.user.pk}:{key}", by=request.user
            )
        except (BkashError, BkashTimeout):
            return Response({"detail": "bKash is unavailable, try again"}, status=502)
        url = txn.raw_response.get("create", {}).get("bkashURL")
        if not url:
            return Response({"detail": "Checkout already closed"}, status=409)
        audit(
            request.user,
            "bkash_initiate",
            "payment",
            txn.payment.public_id,
            {"amount": str(txn.amount), "customer": str(customer.public_id)},
        )
        return Response({"payment": txn.payment.public_id, "bkash_url": url}, status=201)


class BkashCallbackView(APIView):
    """bKash redirects the payer here. Unauthenticated by design; the query string is untrusted."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "bkash_callback"

    @extend_schema(exclude=True)
    def get(self, request):
        payment_id = request.query_params.get("paymentID", "")[:64]
        status = request.query_params.get("status", "")[:16]
        txn = handle_callback(payment_id, status) if payment_id else None
        result = "unknown"
        if txn is not None:
            result = {"completed": "success", "cancelled": "cancel"}.get(txn.status, "failure")
            if txn.status == "unknown":
                result = "pending"
        query = {"status": result}
        if txn is not None:
            query["payment"] = str(txn.payment.public_id)
            audit(
                None,
                "bkash_callback",
                "payment",
                txn.payment.public_id,
                {"result": result, "txn_status": txn.status},
                result="ok" if result in ("success", "pending") else "error",
            )
        return HttpResponseRedirect(f"{settings.BKASH_RESULT_URL}?{urlencode(query)}")
