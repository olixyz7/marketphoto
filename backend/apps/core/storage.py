import os
import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile


class BaseStorage:
    def save(self, file: UploadedFile, folder: str) -> tuple[str, str]:
        raise NotImplementedError


class LocalStorage(BaseStorage):
    def save(self, file: UploadedFile, folder: str) -> tuple[str, str]:
        ext = Path(file.name).suffix.lower() or ".jpg"
        key = f"{folder}/{uuid.uuid4().hex}{ext}"
        dest = Path(settings.MEDIA_ROOT) / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("wb") as f:
            for chunk in file.chunks():
                f.write(chunk)
        url = f"{settings.MEDIA_URL}{key}"
        return url, key


class OSSStorage(BaseStorage):
    """Reserved for future COS/OSS — not in scope for current release."""

    def save(self, file: UploadedFile, folder: str) -> tuple[str, str]:
        raise NotImplementedError("COS/OSS 本期未接入，请使用 STORAGE_BACKEND=local")


def get_storage() -> BaseStorage:
    backend = getattr(settings, "STORAGE_BACKEND", "local")
    if backend == "local":
        return LocalStorage()
    if backend == "oss":
        return OSSStorage()
    return LocalStorage()
