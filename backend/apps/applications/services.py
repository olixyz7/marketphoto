from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Category

from .models import Application, ApplicationStatus, ProductImage, ProductSKU


def generate_application_no() -> str:
    today = datetime.now().strftime("%Y%m%d")
    prefix = f"SP{today}"
    last = (
        Application.objects.filter(application_no__startswith=prefix)
        .order_by("-application_no")
        .first()
    )
    seq = 1
    if last:
        try:
            seq = int(last.application_no[-4:]) + 1
        except ValueError:
            seq = Application.objects.filter(application_no__startswith=prefix).count() + 1
    return f"{prefix}{seq:04d}"


@transaction.atomic
def create_application(
    *,
    category: Category,
    store_name: str = "",
    submitter_ref: str = "",
    submitter_phone: str = "",
    skus_data: list,
    store=None,
    employee=None,
) -> Application:
    if store:
        store_name = store.name
    if employee:
        submitter_ref = employee.employee_no
        submitter_phone = employee.phone or submitter_phone

    app = Application.objects.create(
        application_no=generate_application_no(),
        category=category,
        category_name=category.name,
        store=store,
        employee=employee,
        store_name=store_name or "",
        submitter_ref=submitter_ref or "",
        submitter_phone=submitter_phone or "",
        status=ApplicationStatus.PENDING,
    )
    for idx, sku_data in enumerate(skus_data):
        sku = ProductSKU.objects.create(
            application=app,
            name=sku_data["name"],
            size=sku_data["size"],
            price=sku_data["price"],
            sort_order=sku_data.get("sort_order", idx),
        )
        for img_idx, img in enumerate(sku_data["images"]):
            ProductImage.objects.create(
                sku=sku,
                image_url=img["image_url"],
                storage_key=img["storage_key"],
                is_primary=img.get("is_primary", img_idx == 0),
            )
    return app


def approve_application(application: Application, user) -> Application:
    application.reviewed_by = user
    application.reviewed_at = timezone.now()
    application.reject_reason = ""
    application.status = ApplicationStatus.GENERATING
    application.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "reject_reason", "updated_at"]
    )
    return application


def reject_application(application: Application, user, reason: str) -> Application:
    application.status = ApplicationStatus.REJECTED
    application.reject_reason = reason
    application.reviewed_by = user
    application.reviewed_at = timezone.now()
    application.save(
        update_fields=["status", "reject_reason", "reviewed_by", "reviewed_at", "updated_at"]
    )
    return application
