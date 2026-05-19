from celery import chord, shared_task

from apps.applications.models import Application

from .progress import refresh_application_status_from_generations
from .services import (
    execute_generation_record,
    prepare_application_generation_records,
    prepare_single_sku_generation_record,
)


@shared_task(bind=True, max_retries=2)
def execute_generation_record_task(self, record_id: int):
    try:
        execute_generation_record(record_id)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@shared_task
def finalize_application_generation_task(application_id: int):
    application = Application.objects.get(pk=application_id)
    refresh_application_status_from_generations(application)


def dispatch_application_generation_records(application_id: int, record_ids: list[int]) -> None:
    if not record_ids:
        finalize_application_generation_task(application_id)
        return
    header = [execute_generation_record_task.s(rid) for rid in record_ids]
    chord(header)(finalize_application_generation_task.s(application_id))


def dispatch_single_generation_record(application_id: int, record_id: int) -> None:
    execute_generation_record_task.apply_async(
        args=[record_id],
        link=finalize_application_generation_task.s(application_id),
    )


@shared_task(bind=True, max_retries=2)
def run_application_generation(self, application_id: int, force: bool = False):
    try:
        record_ids = prepare_application_generation_records(application_id, force=force)
        dispatch_application_generation_records(application_id, record_ids)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@shared_task(bind=True, max_retries=2)
def run_sku_generation(
    self,
    application_id: int,
    sku_id: int,
    force: bool = True,
    prompt: str | None = None,
):
    try:
        record_id = prepare_single_sku_generation_record(
            application_id, sku_id, force=force, prompt=prompt
        )
        if record_id is None:
            finalize_application_generation_task(application_id)
            return
        dispatch_single_generation_record(application_id, record_id)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)
