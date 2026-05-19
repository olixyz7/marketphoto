from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.catalog.models import Category


class ApplicationStatus(models.TextChoices):
    PENDING = "pending", "待审核"
    REJECTED = "rejected", "已驳回"
    APPROVED = "approved", "审核通过"
    GENERATING = "generating", "生成中"
    COMPLETED = "completed", "生成完成"
    FAILED = "failed", "生成失败"


class Application(models.Model):
    application_no = models.CharField(max_length=32, unique=True, db_index=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="applications")
    category_name = models.CharField(max_length=64)
    store = models.ForeignKey(
        "stores.Store",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="applications",
    )
    employee = models.ForeignKey(
        "stores.Employee",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="applications",
    )
    store_name = models.CharField(max_length=128, blank=True, default="")
    submitter_ref = models.CharField(max_length=128, blank=True, default="")
    submitter_phone = models.CharField(max_length=20, blank=True, default="")
    status = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.PENDING
    )
    reject_reason = models.TextField(blank=True, default="")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "申请单"
        verbose_name_plural = "申请单"

    def __str__(self):
        return self.application_no


class ProductSKU(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="skus")
    name = models.CharField(max_length=200)
    size = models.CharField(max_length=64)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    generation_prompt = models.TextField(
        blank=True,
        default="",
        help_text="该 SKU 自定义生图描述词；为空时使用类目/全局提示词模板",
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "商品 SKU"
        verbose_name_plural = "商品 SKU"

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    sku = models.ForeignKey(ProductSKU, on_delete=models.CASCADE, related_name="images")
    image_url = models.CharField(max_length=512)
    storage_key = models.CharField(max_length=512)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "id"]
        verbose_name = "商品图片"
        verbose_name_plural = "商品图片"
