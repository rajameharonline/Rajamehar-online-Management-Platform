from django.conf import settings
from django.http import JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.serializers import CompanySerializer


def health(_request):
    return JsonResponse({"status": "ok"})


class CompanyView(APIView):
    """Issuer details for printed invoices/receipts (from settings.COMPANY)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses=CompanySerializer)
    def get(self, request):
        return Response(CompanySerializer(settings.COMPANY).data)
