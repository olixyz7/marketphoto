from django.conf import settings
from django.db import models


class Store(models.Model):
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    address = models.CharField(max_length=256, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        verbose_name = "门店"
        verbose_name_plural = "门店"

    def __str__(self):
        return f"{self.code} · {self.name}"


class EmployeeStatus(models.TextChoices):
    ACTIVE = "active", "启用"
    DISABLED = "disabled", "停用"


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="employee_profile",
    )
    employee_no = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=64)
    phone = models.CharField(max_length=20, blank=True, default="", db_index=True)
    status = models.CharField(
        max_length=20,
        choices=EmployeeStatus.choices,
        default=EmployeeStatus.ACTIVE,
        db_index=True,
    )
    stores = models.ManyToManyField(
        Store,
        through="EmployeeStore",
        related_name="employees",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "员工"
        verbose_name_plural = "员工"

    def __str__(self):
        return f"{self.employee_no} · {self.name}"

    @property
    def is_active(self) -> bool:
        return self.status == EmployeeStatus.ACTIVE


class EmployeeStore(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="store_links")
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="employee_links")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [["employee", "store"]]
        verbose_name = "员工门店"
        verbose_name_plural = "员工门店"

    def __str__(self):
        mark = " [默认]" if self.is_default else ""
        return f"{self.employee.employee_no} @ {self.store.name}{mark}"
