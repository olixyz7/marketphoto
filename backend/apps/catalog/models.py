from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=64, unique=True)
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "产品类目"
        verbose_name_plural = "产品类目"

    def __str__(self):
        return self.name
