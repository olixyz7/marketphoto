"""H5 员工端展示用状态：仅三种（待审核 / 已驳回 / 审核通过）。"""

from django.conf import settings

from .models import Application, ApplicationStatus

# 员工可见三态
EMPLOYEE_STATUS_PENDING = ApplicationStatus.PENDING
EMPLOYEE_STATUS_REJECTED = ApplicationStatus.REJECTED
EMPLOYEE_STATUS_APPROVED = ApplicationStatus.APPROVED

EMPLOYEE_STATUS_LABELS = {
    EMPLOYEE_STATUS_PENDING: "待审核",
    EMPLOYEE_STATUS_REJECTED: "已驳回",
    EMPLOYEE_STATUS_APPROVED: "审核通过",
}

# 审核通过后（含生图中、已完成等）在员工端均展示为「审核通过」
_POST_REVIEW_STATUSES = {
    ApplicationStatus.APPROVED,
    ApplicationStatus.GENERATING,
    ApplicationStatus.COMPLETED,
    ApplicationStatus.FAILED,
}


def build_absolute_media_url(url: str, request=None) -> str:
    if not url:
        return ""
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if request is not None:
        return request.build_absolute_uri(url)
    base = (getattr(settings, "PUBLIC_MEDIA_BASE_URL", "") or "").rstrip("/")
    if base:
        return f"{base}/{url.lstrip('/')}"
    return url if url.startswith("/") else f"/{url}"


def resolve_employee_application_status(application: Application) -> tuple[str, str]:
    """返回 (employee_status, label)，仅 pending / rejected / approved。"""
    raw = application.status
    if raw == ApplicationStatus.PENDING:
        return EMPLOYEE_STATUS_PENDING, EMPLOYEE_STATUS_LABELS[EMPLOYEE_STATUS_PENDING]
    if raw == ApplicationStatus.REJECTED:
        return EMPLOYEE_STATUS_REJECTED, EMPLOYEE_STATUS_LABELS[EMPLOYEE_STATUS_REJECTED]
    if raw in _POST_REVIEW_STATUSES:
        return EMPLOYEE_STATUS_APPROVED, EMPLOYEE_STATUS_LABELS[EMPLOYEE_STATUS_APPROVED]
    return raw, EMPLOYEE_STATUS_LABELS.get(raw, raw)


def employee_status_filter_q(status_filter: str):
    """列表筛选：approved 包含审核通过及后续生图阶段。"""
    if status_filter == EMPLOYEE_STATUS_APPROVED:
        return {"status__in": list(_POST_REVIEW_STATUSES)}
    return {"status": status_filter}
