from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.customers.models import Customer, CustomerDocument, Zone
from apps.customers.zones import ZoneError, validate_parent


class CustomerSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Customer
        fields = [
            "id",
            "customer_code",
            "name",
            "phone",
            "email",
            "address",
            "zone",
            "reseller",
            "status",
            "joined_at",
            "latitude",
            "longitude",
        ]
        read_only_fields = ["status"]

    def validate(self, attrs):
        lat = attrs.get("latitude", getattr(self.instance, "latitude", None))
        lng = attrs.get("longitude", getattr(self.instance, "longitude", None))
        if (lat is None) != (lng is None):
            raise serializers.ValidationError("latitude and longitude go together")
        if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise serializers.ValidationError("location out of range")
        return attrs


class CustomerDocumentSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.UUIDField(source="customer.public_id", read_only=True)
    uploaded_by = serializers.CharField(source="uploaded_by.username", read_only=True)

    class Meta:
        model = CustomerDocument
        fields = [
            "id",
            "customer",
            "kind",
            "original_name",
            "content_type",
            "size",
            "note",
            "uploaded_by",
            "created_at",
        ]


class CustomerDocumentUploadSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=CustomerDocument.Kind.choices)
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    file = serializers.FileField()


class ZoneStatsSerializer(serializers.Serializer):
    customers = serializers.IntegerField()
    active_connections = serializers.IntegerField()
    devices = serializers.IntegerField()
    dues = serializers.DecimalField(max_digits=14, decimal_places=2)


class ZoneSerializer(serializers.ModelSerializer):
    stats = serializers.SerializerMethodField()

    class Meta:
        model = Zone
        fields = ["id", "name", "type", "parent", "stats", "created_at"]
        read_only_fields = ["created_at"]

    @extend_schema_field(ZoneStatsSerializer(allow_null=True))
    def get_stats(self, obj):
        stats = (self.context.get("stats") or {}).get(obj.pk)
        return ZoneStatsSerializer(stats).data if stats is not None else None

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("name is required")
        return value

    def validate(self, attrs):
        parent = attrs.get("parent", getattr(self.instance, "parent", None))
        type_ = attrs.get("type", getattr(self.instance, "type", None))
        name = attrs.get("name", getattr(self.instance, "name", ""))
        try:
            validate_parent(self.instance, parent, type_)
        except ZoneError as exc:
            raise serializers.ValidationError({"parent": str(exc)}) from exc
        dup = Zone.objects.filter(parent=parent, name__iexact=name)
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise serializers.ValidationError({"name": "a zone with this name already exists here"})
        return attrs
