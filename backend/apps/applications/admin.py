from django.contrib import admin

from .models import Application, ProductImage, ProductSKU


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


class ProductSKUInline(admin.TabularInline):
    model = ProductSKU
    extra = 0
    show_change_link = True


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("application_no", "category_name", "status", "store_name", "created_at")
    list_filter = ("status",)
    search_fields = ("application_no", "store_name")
    inlines = [ProductSKUInline]


@admin.register(ProductSKU)
class ProductSKUAdmin(admin.ModelAdmin):
    list_display = ("name", "application", "size", "price")
    inlines = [ProductImageInline]
