from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.core.services import audit
from apps.customers.csv_io import ImportFileError, export_csv, import_csv
from apps.customers.documents import add_document, remove_document
from apps.customers.models import Customer, CustomerDocument
from apps.customers.selectors import customers_queryset
from apps.customers.serializers import (
    CustomerDocumentSerializer,
    CustomerDocumentUploadSerializer,
    CustomerSerializer,
)
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole
from common.uploads import private_file_response


class ImportRowErrorSerializer(serializers.Serializer):
    row = serializers.IntegerField()
    field = serializers.CharField()
    message = serializers.CharField()


class ImportResultSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    valid = serializers.IntegerField()
    created = serializers.IntegerField()
    errors = ImportRowErrorSerializer(many=True)


class ImportUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    commit = serializers.BooleanField(default=False)


class CustomerViewSet(AuditedMixin, viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [HasRole]

    @property
    def allowed_roles(self):
        # bulk export = whole customer list leaving the system; bulk import = admin only
        if self.action == "export_csv":
            return [ADMIN, BILLING]
        if self.action == "import_csv":
            return [ADMIN]
        return [ADMIN, BILLING, SUPPORT]

    lookup_field = "public_id"
    entity = "customer"

    def get_queryset(self):
        p = self.request.query_params
        zone = p.get("zone", "")
        zone_id = int(zone) if zone.isdigit() else None
        return customers_queryset(p.get("search", ""), p.get("status", ""), zone_id)

    def perform_destroy(self, instance):  # soft delete only
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
        self.audit_delete(instance)

    @extend_schema(
        parameters=[
            OpenApiParameter("search", str),
            OpenApiParameter("status", str),
            OpenApiParameter("zone", int),
        ],
        responses={(200, "text/csv"): OpenApiTypes.STR},
    )
    @action(detail=False, methods=["get"], url_path="export")
    def export_csv(self, request):
        qs = self.get_queryset()
        body = export_csv(qs)
        audit(
            request.user,
            "export",
            "customer",
            "",
            {"count": qs.count(), **request.query_params.dict()},
        )
        resp = HttpResponse(body, content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="customers.csv"'
        return resp

    @extend_schema(
        request={"multipart/form-data": ImportUploadSerializer}, responses=ImportResultSerializer
    )
    @action(detail=False, methods=["post"], url_path="import", parser_classes=[MultiPartParser])
    def import_csv(self, request):
        upload = ImportUploadSerializer(data=request.data)
        upload.is_valid(raise_exception=True)
        try:
            result = import_csv(
                upload.validated_data["file"].read(), upload.validated_data["commit"]
            )
        except ImportFileError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if result["created"]:
            audit(request.user, "import", "customer", "", {"created": result["created"]})
        return Response(result)


class CustomerDocumentViewSet(viewsets.ModelViewSet):
    """`/customers/documents/?customer=` list, multipart upload, download, soft delete (admin)."""

    serializer_class = CustomerDocumentSerializer
    permission_classes = [HasRole]
    lookup_field = "public_id"
    http_method_names = ["get", "post", "delete", "head", "options"]
    parser_classes = [MultiPartParser]
    queryset = CustomerDocument.objects.none()

    @property
    def allowed_roles(self):
        return [ADMIN] if self.action == "destroy" else [ADMIN, BILLING, SUPPORT]

    def get_queryset(self):
        qs = CustomerDocument.objects.filter(
            deleted_at__isnull=True, customer__deleted_at__isnull=True
        ).select_related("customer", "uploaded_by")
        if self.action == "list":
            customer = self.request.query_params.get("customer")
            if not customer:
                return qs.none()
            qs = qs.filter(customer__public_id=customer)
        return qs.order_by("-created_at")

    @extend_schema(
        parameters=[OpenApiParameter("customer", str, required=True)],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        request={"multipart/form-data": CustomerDocumentUploadSerializer},
        responses=CustomerDocumentSerializer,
    )
    def create(self, request, *args, **kwargs):
        ser = CustomerDocumentUploadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        customer = get_object_or_404(Customer, public_id=data["customer"], deleted_at__isnull=True)
        doc = add_document(customer, data["file"], data["kind"], data["note"], request.user)
        audit(
            request.user,
            "create",
            "customer_document",
            doc.public_id,
            {"customer": customer.public_id, "kind": doc.kind, "size": doc.size},
        )
        return Response(CustomerDocumentSerializer(doc).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        remove_document(instance)
        audit(self.request.user, "delete", "customer_document", instance.public_id, {})

    @extend_schema(responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def download(self, request, public_id=None):
        doc = self.get_object()
        # NID scans are sensitive: every download is on the audit trail
        audit(request.user, "download", "customer_document", doc.public_id, {"kind": doc.kind})
        return private_file_response(doc.file, doc.original_name, doc.content_type)
