from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.serializers import (
    MeSerializer,
    RoleSerializer,
    SetPasswordSerializer,
    StaffSerializer,
)
from apps.core.services import audit
from common.permissions import ADMIN, HasRole


class StaffViewSet(viewsets.ModelViewSet):
    """Admin-only staff management. No delete: deactivate instead (audit trail keeps FKs)."""

    queryset = User.objects.prefetch_related("roles").order_by("id")
    serializer_class = StaffSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_superuser:
            qs = qs.filter(is_superuser=False)  # admins can't edit superusers
        return qs

    def perform_create(self, serializer):
        user = serializer.save()
        audit(
            self.request.user,
            "create",
            "staff",
            user.pk,
            {"username": user.username, "roles": [r.name for r in user.roles.all()]},
        )

    def perform_update(self, serializer):
        target = serializer.instance
        if target.pk == self.request.user.pk:
            data = serializer.validated_data
            if data.get("is_active") is False:
                raise ValidationError({"is_active": "You cannot deactivate yourself"})
            if (
                "roles" in data
                and ADMIN not in [r.name for r in data["roles"]]
                and not self.request.user.is_superuser
            ):
                raise ValidationError({"roles": "You cannot remove your own admin role"})
        user = serializer.save()
        audit(
            self.request.user,
            "update",
            "staff",
            user.pk,
            {"is_active": user.is_active, "roles": [r.name for r in user.roles.all()]},
        )

    @extend_schema(request=SetPasswordSerializer, responses={204: None})
    @action(detail=True, methods=["post"])
    def set_password(self, request, pk=None):
        user = self.get_object()
        ser = SetPasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user.set_password(ser.validated_data["password"])
        user.save(update_fields=["password"])
        audit(request.user, "set_password", "staff", user.pk)
        return Response(status=204)


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.order_by("name")
    serializer_class = RoleSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN]


class MeView(APIView):
    """Current user + roles, for the frontend to build menus/guards."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(MeSerializer(request.user).data)
