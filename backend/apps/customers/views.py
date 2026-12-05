from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.core.services import audit
from apps.customers.csv_io import ImportFileError, export_csv, import_csv
from apps.customers.selectors import customers_queryset
from apps.customers.serializers import CustomerSerializer
from common.audit_mixin import AuditedMixin
from common.permissions import ADMIN, BILLING, SUPPORT, HasRole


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
        return customers_queryset(p.get("search", ""), p.get("status", ""))

    def perform_destroy(self, instance):  # soft delete only
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
        self.audit_delete(instance)

    @extend_schema(
        parameters=[OpenApiParameter("search", str), OpenApiParameter("status", str)],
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
