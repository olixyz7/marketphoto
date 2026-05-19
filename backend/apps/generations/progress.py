from apps.applications.models import Application, ApplicationStatus

from .models import GenerationRecord, GenerationStatus

TERMINAL_STATUSES = {GenerationStatus.SUCCESS, GenerationStatus.FAILED}
ACTIVE_STATUSES = {GenerationStatus.PENDING, GenerationStatus.RUNNING}


def latest_generation_per_sku(application: Application) -> dict[int, GenerationRecord | None]:
    result: dict[int, GenerationRecord | None] = {}
    for sku in application.skus.all():
        result[sku.id] = sku.generations.order_by("-created_at", "-id").first()
    return result


def compute_generation_progress(application: Application) -> dict:
    skus = list(application.skus.all())
    total = len(skus)
    latest_map = latest_generation_per_sku(application)
    success = failed = running = pending = no_record = 0

    for sku in skus:
        record = latest_map.get(sku.id)
        if not record:
            no_record += 1
            continue
        if record.status == GenerationStatus.SUCCESS:
            success += 1
        elif record.status == GenerationStatus.FAILED:
            failed += 1
        elif record.status == GenerationStatus.RUNNING:
            running += 1
        else:
            pending += 1

    finished = success + failed
    all_finished = total > 0 and (finished + no_record == total) and running == 0 and pending == 0
    # SKU without record while app is generating counts as not finished
    if no_record > 0 and application.status == ApplicationStatus.GENERATING:
        all_finished = False

    is_generation_locked = (
        application.status == ApplicationStatus.GENERATING
        or running > 0
        or pending > 0
    )

    return {
        "total_skus": total,
        "success": success,
        "failed": failed,
        "running": running,
        "pending": pending,
        "no_record": no_record,
        "finished": finished,
        "all_finished": all_finished,
        "is_generation_locked": is_generation_locked,
        "can_regenerate_all": all_finished
        and application.status in (ApplicationStatus.COMPLETED, ApplicationStatus.FAILED)
        and not is_generation_locked,
    }


def refresh_application_status_from_generations(application: Application) -> Application:
    progress = compute_generation_progress(application)
    total = progress["total_skus"]
    if total == 0:
        application.status = ApplicationStatus.FAILED
    elif progress["running"] > 0 or progress["pending"] > 0 or (
        progress["no_record"] > 0 and application.status == ApplicationStatus.GENERATING
    ):
        application.status = ApplicationStatus.GENERATING
    elif progress["failed"] > 0:
        application.status = ApplicationStatus.FAILED
    elif progress["success"] == total:
        application.status = ApplicationStatus.COMPLETED
    application.save(update_fields=["status", "updated_at"])
    return application
