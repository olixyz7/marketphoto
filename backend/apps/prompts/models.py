from django.db import models

from apps.catalog.models import Category


class PromptTemplate(models.Model):
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.CASCADE, related_name="prompt_templates"
    )
    name = models.CharField(max_length=128)
    content = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Prompt 模板"
        verbose_name_plural = "Prompt 模板"

    def __str__(self):
        return self.name
