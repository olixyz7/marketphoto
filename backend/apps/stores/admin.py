from django.contrib import admin

from .models import Employee, EmployeeStore, Store


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active", "created_at")
    search_fields = ("code", "name")
    list_filter = ("is_active",)


class EmployeeStoreInline(admin.TabularInline):
    model = EmployeeStore
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_no", "name", "phone", "status", "created_at")
    search_fields = ("employee_no", "name", "phone")
    list_filter = ("status",)
    inlines = [EmployeeStoreInline]
