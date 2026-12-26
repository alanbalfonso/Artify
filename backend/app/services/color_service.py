"""Color extraction, palette generation, rainbow sorting, and SQLite caching."""

from __future__ import annotations

import colorsys
import io
import json
import math
from collections.abc import Callable
from pathlib import Path

from PIL import Image

from app.core.database import Database
from app.schemas import ColorFamily, ColorInfo


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{max(0, min(255, int(rgb[0]))):02X}{max(0, min(255, int(rgb[1]))):02X}{max(0, min(255, int(rgb[2]))):02X}"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert a #RRGGBB hex string into an (R, G, B) tuple."""
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        return (11, 11, 15)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    """Compute perceptual relative luminance in [0, 1]."""
    r, g, b = (c / 255.0 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _classify_color_family(hue: float, saturation: float, luminance: float) -> ColorFamily:
    if saturation < 0.16 or luminance < 0.08 or (luminance > 0.92 and saturation < 0.25):
        return "neutral"
    if hue < 15 or hue >= 345:
        return "red"
    if hue < 42:
        return "orange"
    if hue < 72:
        return "yellow"
    if hue < 162:
        return "green"
    if hue < 200:
        return "cyan"
    if hue < 258:
        return "blue"
    if hue < 298:
        return "purple"
    return "pink"


def _color_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def extract_colors_from_bytes(image_bytes: bytes) -> ColorInfo:
    """Extract dominant color, 5-color palette, HSV metrics, and family from image bytes."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb_img = img.convert("RGB")
        rgb_img.thumbnail((96, 96), Image.Resampling.BILINEAR)
        quantized = rgb_img.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
        raw_palette = quantized.getpalette() or []
        color_counts = quantized.getcolors() or []

    ranked_colors: list[tuple[int, tuple[int, int, int]]] = []
    for count, idx in sorted(color_counts, key=lambda pair: pair[0], reverse=True):
        base = idx * 3
        if base + 2 < len(raw_palette):
            rgb = (raw_palette[base], raw_palette[base + 1], raw_palette[base + 2])
            ranked_colors.append((count, rgb))

    if not ranked_colors:
        return ColorInfo()

    selected: list[tuple[int, int, int]] = []
    for _, rgb in ranked_colors:
        if all(_color_distance(rgb, existing) >= 34.0 for existing in selected):
            selected.append(rgb)
        if len(selected) == 5:
            break

    # Fill up to 5 colors if the cover is very monochromatic
    for _, rgb in ranked_colors:
        if len(selected) >= 5:
            break
        if rgb not in selected:
            selected.append(rgb)

    # Prefer a vibrant dominant color if the most frequent color is pure black/white and a strong accent exists
    dominant_rgb = ranked_colors[0][1]
    dom_h, dom_s, dom_v = colorsys.rgb_to_hsv(*(c / 255.0 for c in dominant_rgb))
    if dom_s < 0.14:
        for count, rgb in ranked_colors[1:4]:
            _, s_alt, v_alt = colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb))
            if s_alt >= 0.25 and v_alt >= 0.2 and count >= ranked_colors[0][0] * 0.18:
                dominant_rgb = rgb
                dom_h, dom_s, dom_v = colorsys.rgb_to_hsv(*(c / 255.0 for c in dominant_rgb))
                break

    hue_deg = round(dom_h * 360.0, 2)
    lum = round(relative_luminance(dominant_rgb), 4)
    sat = round(dom_s, 4)

    return ColorInfo(
        dominant_hex=_rgb_to_hex(dominant_rgb),
        palette=[_rgb_to_hex(rgb) for rgb in selected],
        hue=hue_deg,
        saturation=sat,
        luminance=lum,
        color_family=_classify_color_family(hue_deg, sat, lum),
    )


def rainbow_sort_key(color: ColorInfo | None) -> tuple[int, float, float]:
    """Sort key producing smooth rainbow gradients, grouping neutrals at the end."""
    if color is None:
        return (2, 0.0, 0.0)
    is_neutral = color.color_family == "neutral" or color.saturation < 0.16
    if is_neutral:
        return (1, color.luminance, color.saturation)
    return (0, color.hue, color.luminance)


class ColorCache:
    """Thread-safe SQLite-backed cache for extracted cover color profiles."""

    def __init__(self, store: Database | Path) -> None:
        if isinstance(store, Database):
            self._db = store
            self._owns_db = False
        else:
            self._db = Database(store)
            self._owns_db = True

    def get(self, key: str) -> ColorInfo | None:
        raw = self._db.get_kv("color_cache", key)
        if not raw:
            return None
        try:
            return ColorInfo(**json.loads(raw))
        except Exception:
            return None

    def set(self, key: str, info: ColorInfo) -> None:
        self._db.set_kv("color_cache", key, json.dumps(info.model_dump(), ensure_ascii=False))

    def set_many(self, entries: dict[str, ColorInfo]) -> None:
        if not entries:
            return
        payloads = {key: json.dumps(info.model_dump(), ensure_ascii=False) for key, info in entries.items()}
        self._db.set_many_kv("color_cache", payloads)

    def get_or_compute(
        self,
        key: str,
        loader: Callable[[], bytes],
        *,
        persist: bool = True,
    ) -> ColorInfo:
        cached = self.get(key)
        if cached is not None:
            return cached

        info = extract_colors_from_bytes(loader())
        if persist:
            self.set(key, info)
        return info

    def close(self) -> None:
        if self._owns_db:
            self._db.close()
