import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageDraw

from .packy_client import PackyImageClient


class BaseImageGenerationProvider(ABC):
    @abstractmethod
    def generate(self, *, source_path: Path, prompt: str, params: dict) -> tuple[str, str]:
        """Return (result_image_url, result_storage_key)."""


class MockImageGenerationProvider(BaseImageGenerationProvider):
    def generate(self, *, source_path: Path, prompt: str, params: dict) -> tuple[str, str]:
        ext = source_path.suffix.lower() or ".jpg"
        key = f"generated/{uuid.uuid4().hex}{ext}"
        dest = Path(settings.MEDIA_ROOT) / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source_path.exists():
            try:
                img = Image.open(source_path).convert("RGB")
                draw = ImageDraw.Draw(img)
                text = "AI Mock"
                draw.rectangle([(10, 10), (120, 40)], fill=(20, 184, 166))
                draw.text((18, 16), text, fill=(255, 255, 255))
                img.save(dest, quality=90)
            except Exception:
                shutil.copy2(source_path, dest)
        else:
            Image.new("RGB", (512, 512), color=(240, 253, 250)).save(dest)
        return f"{settings.MEDIA_URL}{key}", key


class PackyImageGenerationProvider(BaseImageGenerationProvider):
    """Real img2img via Packy API (gpt-image-2, OpenAI Images /edits)."""

    def generate(self, *, source_path: Path, prompt: str, params: dict) -> tuple[str, str]:
        client = PackyImageClient()
        image_bytes = client.edit_image(source_path=source_path, prompt=prompt)

        output_format = getattr(settings, "OPENAI_IMAGE_OUTPUT_FORMAT", "png").lower()
        ext = ".png" if output_format == "png" else ".jpg"
        key = f"generated/{uuid.uuid4().hex}{ext}"
        dest = Path(settings.MEDIA_ROOT) / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(image_bytes)

        return f"{settings.MEDIA_URL}{key}", key


# Alias for settings IMAGE_GENERATION_PROVIDER=openai
OpenAIImageGenerationProvider = PackyImageGenerationProvider


def get_image_provider() -> BaseImageGenerationProvider:
    from apps.system_config.utils import get_config_or_setting

    provider = get_config_or_setting(
        "image_generation_provider", "IMAGE_GENERATION_PROVIDER", "mock"
    ).lower()
    if provider in ("openai", "packy"):
        return PackyImageGenerationProvider()
    return MockImageGenerationProvider()
