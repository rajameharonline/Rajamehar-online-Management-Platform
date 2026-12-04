from rest_framework import serializers

from apps.plans.models import Plan, PlanPrice


class PlanPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanPrice
        fields = ["price", "vat_pct", "effective_from", "effective_to"]


class PlanSerializer(serializers.ModelSerializer):
    prices = PlanPriceSerializer(many=True, read_only=True)

    class Meta:
        model = Plan
        fields = [
            "id",
            "name",
            "download_kbps",
            "upload_kbps",
            "billing_type",
            "validity_days",
            "is_active",
            "prices",
        ]
