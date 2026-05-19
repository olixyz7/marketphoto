from django.db import models


class SystemConfig(models.Model):
    key = models.CharField(max_length=128, unique=True, primary_key=True)
    value = models.TextField(blank=True, default="")
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        verbose_name = "系统配置"
        verbose_name_plural = "系统配置"

    def __str__(self):
        return self.key
