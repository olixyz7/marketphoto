from rest_framework import serializers

from .models import GenerationRecord


class GenerationRecordSerializer(serializers.ModelSerializer):
    application_no = serializers.CharField(source="application.application_no", read_only=True)
    sku_name = serializers.CharField(source="sku.name", read_only=True)

    class Meta:
        model = GenerationRecord
        fields = [
            "id",
            "application",
            "application_no",
            "sku",
            "sku_name",
            "source_image",
            "prompt",
            "model_name",
            "params",
            "status",
            "result_image_url",
            "result_storage_key",
            "error_message",
            "started_at",
            "finished_at",
            "created_at",
        ]
