from django.contrib import admin

from .models import GenerationRecord


@admin.register(GenerationRecord)
class GenerationRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "application", "sku", "status", "model_name", "created_at")
    list_filter = ("status",)
