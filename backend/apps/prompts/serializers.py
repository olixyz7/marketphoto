from rest_framework import serializers

from .models import PromptTemplate
from .services import enforce_single_active_global_template


class PromptTemplateSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, allow_null=True)

    class Meta:
        model = PromptTemplate
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "content",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        instance = super().create(validated_data)
        enforce_single_active_global_template(instance)
        return instance

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        enforce_single_active_global_template(instance)
        return instance
