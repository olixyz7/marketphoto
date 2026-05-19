from django.conf import settings

from .models import SystemConfig


def get_config(key: str, default: str | None = None) -> str | None:
    try:
        row = SystemConfig.objects.filter(key=key).first()
        if row and row.value not in (None, ""):
            return row.value.strip()
    except Exception:
        pass
    return default


def get_config_or_setting(key: str, setting_name: str, default: str = "") -> str:
    val = get_config(key)
    if val is not None:
        return val
    return str(getattr(settings, setting_name, default))
