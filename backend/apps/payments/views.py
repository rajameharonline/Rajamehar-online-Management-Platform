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

from apps.billing.models import Invoice
from apps.core.services import audit
from apps.customers.models import Customer
from apps.payments.bkash import handle_callback, start_checkout
from apps.payments.models import PayLink, Payment
from apps.payments.paylinks import (
    PayLinkError,
    amount_due,
    create_pay_link,
    get_valid_link,
    revoke,
    start_link_checkout,
)
from apps.payments.serializers import (
    BkashCreateResponseSerializer,
    BkashCreateSerializer,
    PayLinkCreatedSerializer,
    PayLinkCreateSerializer,
    PayLinkSerializer,
    PaymentCreateSerializer,
    PaymentDetailSerializer,
    PaymentSerializer,
    PublicCheckoutSerializer,
    PublicInvoiceSerializer,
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
            Payment.objects.select_related(
                "customer", "received_by", "gateway_txn"
            ).prefetch_related("allocations__invoice"),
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


class PayLinkListCreateView(APIView):
    """Staff: create a customer self-pay link for an invoice (the url is shown only here) or list
    an invoice's links with `?invoice=<public_id>` (no tokens in the list)."""

    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING, SUPPORT]

    @extend_schema(responses={200: PayLinkSerializer(many=True)})
    def get(self, request):
        links = PayLink.objects.select_related("invoice", "created_by").order_by("-created_at")
        invoice = request.query_params.get("invoice")
        links = links.filter(invoice__public_id=invoice) if invoice else links.none()
        return Response(PayLinkSerializer(links[:50], many=True).data)

    @extend_schema(request=PayLinkCreateSerializer, responses={201: PayLinkCreatedSerializer})
    def post(self, request):
        ser = PayLinkCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invoice = get_object_or_404(Invoice, public_id=ser.validated_data["invoice"])
        try:
            link, url = create_pay_link(invoice, request.user)
        except PayLinkError as exc:
            return Response({"detail": str(exc)}, status=409)
        audit(request.user, "create", "pay_link", link.public_id, {"invoice": invoice.public_id})
        link.url = url
        return Response(PayLinkCreatedSerializer(link).data, status=201)


class PayLinkRevokeView(APIView):
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, BILLING]

    @extend_schema(request=None, responses={200: PayLinkSerializer})
    def post(self, request, public_id):
        link = get_object_or_404(PayLink, public_id=public_id)
        revoke(link)
        audit(request.user, "revoke", "pay_link", link.public_id, {})
        return Response(PayLinkSerializer(link).data)


class _PublicPayLinkBase(APIView):
    """Unauthenticated: the token in the URL is the only credential. Rate-limited per IP."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "pay_link"

    def _link_or_error(self, token):
        try:
            return get_valid_link(token), None
        except PayLinkError as exc:
            code = 404 if exc.code == "not_found" else 410
            return None, Response({"detail": str(exc)}, status=code)


class PublicPayLinkView(_PublicPayLinkBase):
    @extend_schema(responses={200: PublicInvoiceSerializer})
    def get(self, request, token):
        link, error = self._link_or_error(token)
        if error:
            return error
        inv = link.invoice
        data = {
            "invoice_no": inv.invoice_no,
            "customer_name": inv.customer.name,
            "customer_code": inv.customer.customer_code,
            "period_month": inv.period_month,
            "total": inv.total,
            "amount_due": amount_due(inv),
            "status": inv.status,
            "expires_at": link.expires_at,
        }
        return Response(PublicInvoiceSerializer(data).data)


class PublicPayLinkCheckoutView(_PublicPayLinkBase):
    @extend_schema(request=None, responses={201: PublicCheckoutSerializer})
    def post(self, request, token):
        link, error = self._link_or_error(token)
        if error:
            return error
        try:
            txn, url = start_link_checkout(link)
        except PayLinkError as exc:
            return Response({"detail": str(exc)}, status=409 if exc.code == "not_payable" else 502)
        except (BkashError, BkashTimeout):
            return Response({"detail": "bKash এখন পাওয়া যাচ্ছে না, পরে চেষ্টা করুন"}, status=502)
        audit(
            None,
            "bkash_initiate",
            "payment",
            txn.payment.public_id,
            {"amount": str(txn.amount), "pay_link": link.public_id},
        )
        return Response({"bkash_url": url}, status=201)
