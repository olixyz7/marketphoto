from pathlib import Path

from django.conf import settings
from django.utils import timezone

from apps.applications.models import Application, ApplicationStatus, ProductImage, ProductSKU
from apps.prompts.models import PromptTemplate
from apps.prompts.services import render_prompt

from .models import GenerationRecord, GenerationStatus
from .progress import refresh_application_status_from_generations
from .providers import get_image_provider


def pick_source_image(sku) -> ProductImage | None:
    img = sku.images.filter(is_primary=True).first()
    if img:
        return img
    return sku.images.first()


def resolve_model_name() -> str:
    from apps.system_config.utils import get_config_or_setting

    provider = get_config_or_setting(
        "image_generation_provider", "IMAGE_GENERATION_PROVIDER", "mock"
    ).lower()
    if provider == "mock":
        return "mock"
    return get_config_or_setting("openai_image_model", "OPENAI_IMAGE_MODEL", "gpt-image-2")


def build_generation_params(model_name: str) -> dict:
    from apps.system_config.utils import get_config_or_setting

    return {
        "provider": get_config_or_setting(
            "image_generation_provider", "IMAGE_GENERATION_PROVIDER", "mock"
        ),
        "model": model_name,
        "size": get_config_or_setting("openai_image_size", "OPENAI_IMAGE_SIZE", "1024x1024"),
        "quality": get_config_or_setting("openai_image_quality", "OPENAI_IMAGE_QUALITY", "low"),
        "output_format": get_config_or_setting(
            "openai_image_output_format", "OPENAI_IMAGE_OUTPUT_FORMAT", "jpeg"
        ),
        "input_fidelity": get_config_or_setting(
            "openai_image_input_fidelity", "OPENAI_IMAGE_INPUT_FIDELITY", "high"
        ),
    }


def resolve_template_prompt(category_id: int, sku: ProductSKU) -> str:
    template = (
        PromptTemplate.objects.filter(category_id=category_id, is_active=True).first()
        or PromptTemplate.objects.filter(category__isnull=True, is_active=True).first()
    )
    content = template.content if template else (
        "将超市实拍商品图转为电商白底主图，商品：{{product_name}}，规格：{{size}}，价格：{{price}}元"
    )
    return render_prompt(
        content,
        {
            "category_name": sku.application.category_name,
            "product_name": sku.name,
            "size": sku.size,
            "price": str(sku.price),
        },
    )


def resolve_prompt_for_sku(
    application: Application,
    sku: ProductSKU,
    *,
    custom_prompt: str | None = None,
    use_sku_override: bool = True,
) -> tuple[str, str]:
    """Return (prompt, model_name) actually used for generation."""
    model_name = resolve_model_name()
    if custom_prompt is not None and custom_prompt.strip():
        return custom_prompt.strip(), model_name
    if use_sku_override and (sku.generation_prompt or "").strip():
        return sku.generation_prompt.strip(), model_name
    return resolve_template_prompt(application.category_id, sku), model_name


def resolve_prompt(category_id: int, sku) -> tuple[str, str]:
    """Backward-compatible helper."""
    application = sku.application
    return resolve_prompt_for_sku(application, sku, use_sku_override=True)


def create_pending_generation_record(
    application: Application,
    sku: ProductSKU,
    *,
    custom_prompt: str | None = None,
) -> GenerationRecord | None:
    source = pick_source_image(sku)
    if not source:
        return None
    prompt, model_name = resolve_prompt_for_sku(application, sku, custom_prompt=custom_prompt)
    params = build_generation_params(model_name)
    return GenerationRecord.objects.create(
        application=application,
        sku=sku,
        source_image=source,
        prompt=prompt,
        model_name=model_name,
        params=params,
        status=GenerationStatus.PENDING,
    )


def execute_generation_record(record_id: int) -> GenerationRecord:
    record = (
        GenerationRecord.objects.select_related(
            "application", "sku", "source_image"
        )
        .get(pk=record_id)
    )
    if record.status in TERMINAL_STATUSES:
        return record

    record.status = GenerationStatus.RUNNING
    if not record.started_at:
        record.started_at = timezone.now()
    record.save(update_fields=["status", "started_at", "updated_at"])

    source_path = Path(settings.MEDIA_ROOT) / record.source_image.storage_key
    provider = get_image_provider()
    try:
        url, key = provider.generate(
            source_path=source_path,
            prompt=record.prompt,
            params=record.params,
        )
        record.status = GenerationStatus.SUCCESS
        record.result_image_url = url
        record.result_storage_key = key
        record.error_message = ""
        record.finished_at = timezone.now()
        record.save()
    except Exception as exc:
        record.status = GenerationStatus.FAILED
        record.error_message = str(exc)
        record.finished_at = timezone.now()
        record.save()
    return record


TERMINAL_STATUSES = {GenerationStatus.SUCCESS, GenerationStatus.FAILED}


def prepare_application_generation_records(
    application_id: int, force: bool = False
) -> list[int]:
    """为整单全部 SKU 创建排队记录，返回 record id 列表。"""
    application = Application.objects.prefetch_related("skus__images").get(pk=application_id)
    application.status = ApplicationStatus.GENERATING
    application.save(update_fields=["status", "updated_at"])

    if force:
        GenerationRecord.objects.filter(application=application).delete()

    record_ids: list[int] = []
    for sku in application.skus.all():
        record = create_pending_generation_record(application, sku)
        if record:
            record_ids.append(record.id)
    return record_ids


def prepare_single_sku_generation_record(
    application_id: int,
    sku_id: int,
    *,
    force: bool = True,
    prompt: str | None = None,
) -> int | None:
    """单 SKU 创建排队记录，返回 record id。"""
    application = Application.objects.prefetch_related("skus__images").get(pk=application_id)
    sku = application.skus.filter(pk=sku_id).first()
    if not sku:
        raise ValueError("SKU 不存在")

    if prompt is not None:
        sku.generation_prompt = prompt.strip()
        sku.save(update_fields=["generation_prompt", "updated_at"])

    application.status = ApplicationStatus.GENERATING
    application.save(update_fields=["status", "updated_at"])

    if force:
        GenerationRecord.objects.filter(application=application, sku=sku).delete()

    record = create_pending_generation_record(
        application,
        sku,
        custom_prompt=prompt if prompt is not None else None,
    )
    return record.id if record else None


def run_generation_for_sku(
    application_id: int,
    sku_id: int,
    force: bool = True,
    *,
    prompt: str | None = None,
):
    """Backward-compatible entry; prefer Celery task + prepare_single_sku_generation_record."""
    record_id = prepare_single_sku_generation_record(
        application_id, sku_id, force=force, prompt=prompt
    )
    if record_id is None:
        application = Application.objects.get(pk=application_id)
        refresh_application_status_from_generations(application)
