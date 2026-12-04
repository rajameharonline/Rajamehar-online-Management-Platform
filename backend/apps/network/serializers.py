from rest_framework import serializers

from apps.network.models import CredentialRef, Device


class CredentialRefSerializer(serializers.ModelSerializer):
    """Only the vault key is stored; the secret itself stays in the vault."""

    class Meta:
        model = CredentialRef
        fields = ["id", "vault_key", "kind", "updated_at"]

    def validate_vault_key(self, value):
        if not value.replace("_", "").isalnum():
            raise serializers.ValidationError("Use letters, digits and underscore only")
        return value.lower()


class DeviceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Device
        fields = [
            "id",
            "type",
            "vendor",
            "model",
            "name",
            "mgmt_ip",
            "api_port",
            "firmware",
            "zone",
            "credential",
            "radius_credential",
            "is_active",
            "last_seen",
        ]
        read_only_fields = ["last_seen"]

    def validate(self, attrs):
        cred = attrs.get("credential", getattr(self.instance, "credential", None))
        if cred and cred.kind == CredentialRef.Kind.RADIUS:
            raise serializers.ValidationError({"credential": "Must be an api/ssh/snmp credential"})
        rad = attrs.get("radius_credential", getattr(self.instance, "radius_credential", None))
        if rad and rad.kind != CredentialRef.Kind.RADIUS:
            raise serializers.ValidationError({"radius_credential": "Must be a radius credential"})
        return attrs
