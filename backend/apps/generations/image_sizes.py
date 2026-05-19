"""Packy gpt-image-2 支持的 size 参数（见官方文档尺寸限制）。"""

# 文档列出的常用尺寸 + auto
PACKY_GPT_IMAGE_SIZES = (
    "auto",
    "1024x1024",
    "1536x1024",
    "1024x1536",
    "1536x864",
    "2048x2048",
    "2048x1152",
    "3840x2160",
    "2160x3840",
)

DEFAULT_IMAGE_SIZE = "1024x1024"

# 宽、高须为 16 的倍数；总像素 ∈ [655360, 8294400]；长边/短边 ≤ 3:1；单边 ≤ 3840
MIN_PIXEL_BUDGET = 655_360
MAX_PIXEL_BUDGET = 8_294_400
MAX_EDGE_PX = 3840


def parse_size(size: str) -> tuple[int, int] | None:
    size = (size or "").strip().lower()
    if size == "auto":
        return None
    if "x" not in size:
        return None
    try:
        w, h = size.split("x", 1)
        return int(w), int(h)
    except ValueError:
        return None


def validate_packy_image_size(size: str) -> str:
    """校验并规范化 size，非法时抛出 ValueError。"""
    raw = (size or DEFAULT_IMAGE_SIZE).strip()
    if raw == "auto":
        return "auto"
    if raw not in PACKY_GPT_IMAGE_SIZES:
        allowed = "、".join(s for s in PACKY_GPT_IMAGE_SIZES if s != "auto")
        raise ValueError(f"不支持的输出尺寸「{raw}」，可选：{allowed}，或 auto")

    dims = parse_size(raw)
    if not dims:
        raise ValueError(f"尺寸格式无效：{raw}，请使用如 1024x1024")
    w, h = dims
    if w % 16 != 0 or h % 16 != 0:
        raise ValueError("宽和高必须是 16 的倍数")
    if w > MAX_EDGE_PX or h > MAX_EDGE_PX:
        raise ValueError(f"单边长度不能超过 {MAX_EDGE_PX} 像素")
    long_side, short_side = max(w, h), min(w, h)
    if short_side == 0 or long_side / short_side > 3:
        raise ValueError("长边与短边比例不能超过 3:1")
    pixels = w * h
    if pixels < MIN_PIXEL_BUDGET:
        raise ValueError(
            f"分辨率 {raw} 像素数 {pixels} 低于 Packy 最小要求 {MIN_PIXEL_BUDGET}（例如 512x512 不可用）"
        )
    if pixels > MAX_PIXEL_BUDGET:
        raise ValueError(f"分辨率 {raw} 超过 Packy 最大像素预算 {MAX_PIXEL_BUDGET}")
    return raw


def packy_image_size_choices() -> list[dict[str, str]]:
    labels = {
        "auto": "自动",
        "1024x1024": "正方形 1K",
        "1536x1024": "横向 3:2",
        "1024x1536": "纵向 2:3",
        "1536x864": "横向 16:9（约）",
        "2048x2048": "正方形 2K",
        "2048x1152": "横向 2K 宽屏",
        "3840x2160": "4K 横向",
        "2160x3840": "4K 纵向",
    }
    return [{"value": s, "label": f"{s}（{labels.get(s, '')}）"} for s in PACKY_GPT_IMAGE_SIZES]
