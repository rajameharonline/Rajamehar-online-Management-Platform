from rest_framework import mixins, viewsets

from apps.monitoring.selectors import sessions_queryset
from apps.monitoring.serializers import RadiusSessionSerializer
from common.permissions import ADMIN, NOC, SUPPORT, HasRole


class RadiusSessionViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Read-only session log. Filters: `?connection=<public_id>`, `?mac_mismatch=true`."""

    serializer_class = RadiusSessionSerializer
    permission_classes = [HasRole]
    allowed_roles = [ADMIN, NOC, SUPPORT]

    def get_queryset(self):
        return sessions_queryset(self.request.query_params)
