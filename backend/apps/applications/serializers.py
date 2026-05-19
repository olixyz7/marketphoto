from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from apps.catalog.models import Category

from apps.applications.h5_status import build_absolute_media_url, resolve_employee_application_status
from apps.generations.models import GenerationRecord
from apps.generations.progress import compute_generation_progress
from apps.generations.serializers import GenerationRecordSerializer
from apps.generations.services import resolve_prompt_for_sku

from .models import Application, ProductImage, ProductSKU


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image_url", "storage_key", "is_primary", "created_at"]


class ProductSKUSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = ProductSKU
        fields = [
            "id",
            "name",
            "size",
            "price",
            "generation_prompt",
            "sort_order",
            "images",
            "created_at",
            "updated_at",
        ]


class AdminProductSKUSerializer(ProductSKUSerializer):
    default_prompt = serializers.SerializerMethodField()
    latest_generation = serializers.SerializerMethodField()

    class Meta(ProductSKUSerializer.Meta):
        fields = ProductSKUSerializer.Meta.fields + ["default_prompt", "latest_generation"]

    def get_default_prompt(self, obj):
        application = self.context.get("application") or obj.application
        prompt, _ = resolve_prompt_for_sku(application, obj, use_sku_override=False)
        return prompt

    def get_latest_generation(self, obj):
        record = obj.generations.order_by("-created_at", "-id").first()
        if not record:
            return None
        return GenerationRecordSerializer(record).data


class H5ProductImageInputSerializer(serializers.Serializer):
    storage_key = serializers.CharField(max_length=512)
    image_url = serializers.CharField(max_length=512, required=False, allow_blank=True)
    is_primary = serializers.BooleanField(required=False, default=False)


class H5SKUInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    size = serializers.CharField(max_length=64)
    price = serializers.CharField(max_length=32)
    sort_order = serializers.IntegerField(required=False, min_value=0)
    images = H5ProductImageInputSerializer(many=True)

    def validate_price(self, value):
        try:
            price = Decimal(str(value).replace("¥", "").replace(",", "").strip())
        except (InvalidOperation, ValueError) as exc:
            raise serializers.ValidationError("价格格式不正确") from exc
        if price < 0:
            raise serializers.ValidationError("价格不能为负数")
        return price

    def validate_images(self, images):
        if not images:
            raise serializers.ValidationError("至少上传 1 张图片")
        if len(images) > 3:
            raise serializers.ValidationError("每个 SKU 最多 3 张图片")
        return images


class H5ApplicationCreateSerializer(serializers.Serializer):
    category_id = serializers.IntegerField()
    store_id = serializers.IntegerField(required=False, allow_null=True)
    store_name = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    submitter_ref = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    submitter_phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    skus = H5SKUInputSerializer(many=True)

    def validate_category_id(self, value):
        try:
            category = Category.objects.get(pk=value, is_active=True)
        except Category.DoesNotExist as exc:
            raise serializers.ValidationError("类目不存在或已停用") from exc
        self.context["category"] = category
        return value

    def validate_skus(self, skus):
        if not skus:
            raise serializers.ValidationError("至少添加 1 个 SKU")
        if len(skus) > 10:
            raise serializers.ValidationError("每个类目最多 10 个 SKU")
        return skus


class H5ApplicationSuccessSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    message = serializers.CharField()
    category_name = serializers.CharField()
    sku_count = serializers.IntegerField()


class H5MyApplicationSerializer(serializers.ModelSerializer):
    sku_count = serializers.SerializerMethodField()
    employee_status = serializers.SerializerMethodField()
    employee_status_label = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id",
            "application_no",
            "category_name",
            "store_name",
            "status",
            "employee_status",
            "employee_status_label",
            "sku_count",
            "created_at",
        ]

    def get_sku_count(self, obj):
        if hasattr(obj, "sku_count_anno"):
            return obj.sku_count_anno
        return obj.skus.count()

    def get_employee_status(self, obj):
        return resolve_employee_application_status(obj)[0]

    def get_employee_status_label(self, obj):
        return resolve_employee_application_status(obj)[1]


class H5GenerationBriefSerializer(serializers.ModelSerializer):
    result_image_url = serializers.SerializerMethodField()

    class Meta:
        model = GenerationRecord
        fields = ["status", "result_image_url", "error_message", "finished_at"]

    def get_result_image_url(self, obj):
        request = self.context.get("request")
        return build_absolute_media_url(obj.result_image_url or "", request)


class H5ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "image_url", "storage_key", "is_primary", "created_at"]

    def get_image_url(self, obj):
        request = self.context.get("request")
        return build_absolute_media_url(obj.image_url or "", request)


class H5ApplicationSKUSerializer(serializers.ModelSerializer):
    images = H5ProductImageSerializer(many=True, read_only=True)
    latest_generation = serializers.SerializerMethodField()

    class Meta:
        model = ProductSKU
        fields = ["id", "name", "size", "price", "sort_order", "images", "latest_generation"]

    def get_latest_generation(self, obj):
        record = obj.generations.order_by("-created_at", "-id").first()
        if not record:
            return None
        return H5GenerationBriefSerializer(record, context=self.context).data


class H5ApplicationDetailSerializer(serializers.ModelSerializer):
    skus = H5ApplicationSKUSerializer(many=True, read_only=True)
    generation_progress = serializers.SerializerMethodField()
    sku_count = serializers.SerializerMethodField()
    employee_status = serializers.SerializerMethodField()
    employee_status_label = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id",
            "application_no",
            "category_name",
            "store_name",
            "status",
            "employee_status",
            "employee_status_label",
            "reject_reason",
            "sku_count",
            "created_at",
            "updated_at",
            "skus",
            "generation_progress",
        ]

    def get_sku_count(self, obj):
        if hasattr(obj, "sku_count_anno"):
            return obj.sku_count_anno
        return obj.skus.count()

    def get_employee_status(self, obj):
        return resolve_employee_application_status(obj)[0]

    def get_employee_status_label(self, obj):
        return resolve_employee_application_status(obj)[1]

    def get_generation_progress(self, obj):
        progress = compute_generation_progress(obj)
        return {
            "total_skus": progress["total_skus"],
            "finished": progress["finished"],
            "success": progress["success"],
            "failed": progress["failed"],
            "running": progress["running"],
            "pending": progress["pending"],
            "is_active": progress["is_generation_locked"],
        }

    def to_representation(self, instance):
        self.fields["skus"].context.update(self.context)
        return super().to_representation(instance)


class ApplicationListSerializer(serializers.ModelSerializer):
    sku_count = serializers.SerializerMethodField()
    employee_name = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id",
            "application_no",
            "category_name",
            "sku_count",
            "store_name",
            "employee_name",
            "submitter_phone",
            "status",
            "created_at",
        ]

    def get_employee_name(self, obj):
        if obj.employee_id:
            return obj.employee.name
        return ""

    def get_sku_count(self, obj):
        if hasattr(obj, "sku_count_anno"):
            return obj.sku_count_anno
        return obj.skus.count()


class ApplicationDetailSerializer(serializers.ModelSerializer):
    skus = AdminProductSKUSerializer(many=True, read_only=True)
    generations = GenerationRecordSerializer(many=True, read_only=True)
    reviewed_by_name = serializers.SerializerMethodField()
    generation_progress = serializers.SerializerMethodField()
    employee_name = serializers.SerializerMethodField()
    store_code = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id",
            "application_no",
            "category",
            "category_name",
            "store",
            "store_name",
            "store_code",
            "employee",
            "employee_name",
            "submitter_ref",
            "submitter_phone",
            "status",
            "reject_reason",
            "reviewed_by",
            "reviewed_by_name",
            "reviewed_at",
            "created_at",
            "updated_at",
            "skus",
            "generations",
            "generation_progress",
        ]

    def get_reviewed_by_name(self, obj):
        if obj.reviewed_by:
            return obj.reviewed_by.username
        return None

    def get_employee_name(self, obj):
        return obj.employee.name if obj.employee_id else ""

    def get_store_code(self, obj):
        return obj.store.code if obj.store_id else ""

    def get_generation_progress(self, obj):
        return compute_generation_progress(obj)

    def to_representation(self, instance):
        self.fields["skus"].context["application"] = instance
        return super().to_representation(instance)


class RejectSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)

    def validate_reason(self, value):
        if not value.strip():
            raise serializers.ValidationError("请填写驳回原因")
        return value.strip()


class RegenerateSkuSerializer(serializers.Serializer):
    prompt = serializers.CharField(required=False, allow_blank=True, max_length=4000)

    def validate_prompt(self, value):
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError("描述词不能为空")
        return stripped
