from rest_framework import serializers

from apps.generations.image_sizes import DEFAULT_IMAGE_SIZE, validate_packy_image_size

from .models import SystemConfig


class SystemConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfig
        fields = ["key", "value", "description"]

    def validate(self, attrs):
        key = attrs.get("key")
        if self.instance:
            key = key or self.instance.key
        if key == "openai_image_size" and "value" in attrs:
            raw = (attrs.get("value") or "").strip()
            if not raw:
                attrs["value"] = DEFAULT_IMAGE_SIZE
            else:
                try:
                    attrs["value"] = validate_packy_image_size(raw)
                except ValueError as exc:
                    raise serializers.ValidationError({"value": str(exc)}) from exc
        return attrs
