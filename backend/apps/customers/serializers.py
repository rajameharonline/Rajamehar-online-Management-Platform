from rest_framework import serializers

from apps.customers.models import Customer, CustomerDocument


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
