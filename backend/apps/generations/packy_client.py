"""Packy API client — OpenAI Images API compatible (gpt-image-2)."""

from __future__ import annotations

import base64
import logging
from pathlib import Path

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

MIME_BY_SUFFIX = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class PackyAPIError(RuntimeError):
    """Raised when Packy Images API returns an error."""


class PackyImageClient:
    """
    Packy gpt-image-2 via POST /v1/images/edits (img2img).
    Docs: https://docs.packyapi.com/docs/paint/GPTImage.html
    """

    def __init__(self) -> None:
        self.api_key = (settings.OPENAI_API_KEY or "").strip()
        if not self.api_key:
            raise PackyAPIError("OPENAI_API_KEY 未配置")
        self.base_url = self._normalize_base(settings.OPENAI_API_BASE)
        from apps.system_config.utils import get_config_or_setting

        self.model = get_config_or_setting("openai_image_model", "OPENAI_IMAGE_MODEL", "gpt-image-2")
        self.timeout = int(get_config_or_setting("openai_image_timeout", "OPENAI_IMAGE_TIMEOUT", "300"))

    @staticmethod
    def _normalize_base(base: str) -> str:
        base = (base or "https://www.packyapi.com").rstrip("/")
        if base.endswith("/v1"):
            return base
        return f"{base}/v1"

    @property
    def edits_url(self) -> str:
        return f"{self.base_url}/images/edits"

    def edit_image(self, *, source_path: Path, prompt: str) -> bytes:
        if not source_path.is_file():
            raise PackyAPIError(f"源图不存在: {source_path}")

        suffix = source_path.suffix.lower() or ".jpg"
        mime = MIME_BY_SUFFIX.get(suffix, "image/jpeg")
        from apps.system_config.utils import get_config_or_setting

        output_format = get_config_or_setting(
            "openai_image_output_format", "OPENAI_IMAGE_OUTPUT_FORMAT", "jpeg"
        )

        from apps.generations.image_sizes import DEFAULT_IMAGE_SIZE, validate_packy_image_size

        raw_size = get_config_or_setting(
            "openai_image_size", "OPENAI_IMAGE_SIZE", DEFAULT_IMAGE_SIZE
        )
        try:
            image_size = validate_packy_image_size(raw_size)
        except ValueError as exc:
            raise PackyAPIError(str(exc)) from exc

        form_data = {
            "model": self.model,
            "prompt": prompt,
            "size": image_size,
            "quality": get_config_or_setting("openai_image_quality", "OPENAI_IMAGE_QUALITY", "low"),
            "output_format": output_format,
            "response_format": get_config_or_setting(
                "openai_image_response_format", "OPENAI_IMAGE_RESPONSE_FORMAT", "url"
            ),
            "input_fidelity": get_config_or_setting(
                "openai_image_input_fidelity", "OPENAI_IMAGE_INPUT_FIDELITY", "high"
            ),
            "n": "1",
        }

        headers = {"Authorization": f"Bearer {self.api_key}"}

        with source_path.open("rb") as image_file:
            files = {"image": (source_path.name, image_file, mime)}
            logger.info(
                "Packy images/edits model=%s size=%s source=%s",
                self.model,
                form_data["size"],
                source_path.name,
            )
            response = requests.post(
                self.edits_url,
                headers=headers,
                data=form_data,
                files=files,
                timeout=self.timeout,
            )

        if not response.ok:
            raise PackyAPIError(self._format_error(response))

        body = response.json()
        return self._extract_image_bytes(body)

    def _format_error(self, response: requests.Response) -> str:
        try:
            payload = response.json()
            err = payload.get("error")
            if isinstance(err, dict):
                message = err.get("message") or err.get("code") or str(err)
            else:
                message = payload.get("message") or str(payload)
        except ValueError:
            message = response.text[:500] or response.reason
        return f"Packy API 错误 ({response.status_code}): {message}"

    def _extract_image_bytes(self, body: dict) -> bytes:
        items = body.get("data") or []
        if not items:
            raise PackyAPIError("Packy API 返回空 data")

        item = items[0]
        if item.get("b64_json"):
            return base64.b64decode(item["b64_json"])

        url = item.get("url")
        if url:
            download = requests.get(url, timeout=self.timeout)
            if not download.ok:
                raise PackyAPIError(
                    f"下载生成图失败 ({download.status_code}): {download.text[:200]}"
                )
            return download.content

        raise PackyAPIError("Packy API 响应缺少 url 与 b64_json")
