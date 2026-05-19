from django.db import models

from apps.applications.models import Application, ProductImage, ProductSKU


class GenerationStatus(models.TextChoices):
    PENDING = "pending", "待生成"
    RUNNING = "running", "生成中"
    SUCCESS = "success", "成功"
    FAILED = "failed", "失败"


class GenerationRecord(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="generations")
    sku = models.ForeignKey(ProductSKU, on_delete=models.CASCADE, related_name="generations")
    source_image = models.ForeignKey(ProductImage, on_delete=models.PROTECT, related_name="generations")
    prompt = models.TextField(blank=True, default="")
    model_name = models.CharField(max_length=64, blank=True, default="")
    params = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20, choices=GenerationStatus.choices, default=GenerationStatus.PENDING
    )
    result_image_url = models.CharField(max_length=512, blank=True, default="")
    result_storage_key = models.CharField(max_length=512, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "生图记录"
        verbose_name_plural = "生图记录"
