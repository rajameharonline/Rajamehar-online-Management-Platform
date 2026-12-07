import secrets

from rest_framework import serializers

from apps.connections.models import Connection, ConnectionMac, PlanChange
from apps.customers.models import Customer


class MacSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConnectionMac
        fields = ["mac", "is_active", "first_seen", "last_seen"]
        read_only_fields = ["first_seen", "last_seen"]

    def validate_mac(self, value):
        from common.mac import normalize_mac

        try:
            return normalize_mac(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class ConnectionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    customer = serializers.SlugRelatedField(slug_field="public_id", queryset=Customer.objects.all())
    macs = MacSerializer(many=True, read_only=True)
    pppoe_password = serializers.CharField(
        write_only=True, required=False, min_length=6, max_length=64
    )
    # live status, annotated by monitoring.selectors.with_online_status (None on create/update)
    online_status = serializers.CharField(read_only=True, default=None)
    pppoe_status = serializers.CharField(read_only=True, default=None)
    onu_status = serializers.CharField(read_only=True, default=None)
    last_online_at = serializers.DateTimeField(read_only=True, default=None)

    class Meta:
        model = Connection
        fields = [
            "id",
            "customer",
            "plan",
            "type",
            "pppoe_username",
            "pppoe_password",
            "static_ip",
            "nas",
            "status",
            "activated_at",
            "billing_day",
            "sync_status",
            "sync_error",
            "synced_at",
            "online_status",
            "pppoe_status",
            "onu_status",
            "last_online_at",
            "macs",
        ]
        # status changes only via actions; sync_* is written only by the device gateway
        read_only_fields = ["status", "activated_at", "sync_status", "sync_error", "synced_at"]

    def validate_plan(self, value):
        if self.instance is not None and value != self.instance.plan:
            raise serializers.ValidationError("use the change-plan action (pro-rata billing)")
        return value

    def validate_billing_day(self, value):
        if not 1 <= value <= 28:
            raise serializers.ValidationError("billing_day must be 1-28")
        return value

    def _apply_password(self, instance, password):
        if password:
            instance.set_pppoe_password(password)
        elif not instance.password_ref:
            instance.set_pppoe_password(secrets.token_urlsafe(9))

    def create(self, validated_data):
        password = validated_data.pop("pppoe_password", None)
        instance = Connection(**validated_data)
        self._apply_password(instance, password)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        password = validated_data.pop("pppoe_password", None)
        self._apply_password(instance, password)
        return super().update(instance, validated_data)


class StatusChangeSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=200)


class PlanChangeRequestSerializer(serializers.Serializer):
    plan = serializers.IntegerField()
    reason = serializers.CharField(max_length=200)


class PlanQuoteSerializer(serializers.Serializer):
    plan = serializers.IntegerField()
    plan_name = serializers.CharField()
    days_remaining = serializers.IntegerField()
    days_in_month = serializers.IntegerField()
    net = serializers.DecimalField(max_digits=12, decimal_places=2)
    vat = serializers.DecimalField(max_digits=12, decimal_places=2)
    total = serializers.DecimalField(max_digits=12, decimal_places=2)
    billed_this_month = serializers.BooleanField()


class PlanChangeSerializer(serializers.ModelSerializer):
    from_plan = serializers.CharField(source="from_plan.name")
    to_plan = serializers.CharField(source="to_plan.name")
    invoice = serializers.UUIDField(source="invoice.public_id", default=None)
    invoice_no = serializers.CharField(source="invoice.invoice_no", default=None)
    adjustment_pending = serializers.SerializerMethodField()
    changed_by = serializers.CharField(source="changed_by.username", default=None)

    class Meta:
        model = PlanChange
        fields = [
            "id",
            "from_plan",
            "to_plan",
            "changed_at",
            "days_remaining",
            "days_in_month",
            "prorata_amount",
            "invoice",
            "invoice_no",
            "adjustment_pending",
            "reason",
            "changed_by",
        ]

    def get_adjustment_pending(self, obj) -> bool | None:
        return None if obj.adjustment is None else obj.adjustment.approved_at is None
