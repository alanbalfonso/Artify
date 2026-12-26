"""Unit tests for color extraction and rainbow sorting."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

from app.models import ColorInfo
from app.services.color_service import extract_colors_from_bytes, rainbow_sort_key


def _solid_png(rgb: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (100, 100), rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_extract_colors_identifies_color_families():
    red_info = extract_colors_from_bytes(_solid_png((220, 35, 35)))
    blue_info = extract_colors_from_bytes(_solid_png((30, 90, 230)))
    gray_info = extract_colors_from_bytes(_solid_png((90, 90, 90)))

    assert red_info.color_family == "red"
    assert blue_info.color_family == "blue"
    assert gray_info.color_family == "neutral"
    assert 1 <= len(red_info.palette) <= 5


def test_extract_colors_multi_color_palette():
    img = Image.new("RGB", (120, 120), (20, 20, 20))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 60, 60], fill=(230, 50, 50))
    draw.rectangle([60, 0, 120, 60], fill=(50, 200, 90))
    draw.rectangle([0, 60, 60, 120], fill=(50, 90, 230))
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    info = extract_colors_from_bytes(buf.getvalue())
    assert len(info.palette) == 5
    assert info.dominant_hex.startswith("#")


def test_rainbow_sort_places_neutrals_after_chromatic():
    red = ColorInfo(dominant_hex="#E62222", hue=0.0, saturation=0.85, luminance=0.45, color_family="red")
    blue = ColorInfo(dominant_hex="#2244E6", hue=230.0, saturation=0.85, luminance=0.45, color_family="blue")
    neutral = ColorInfo(dominant_hex="#555555", hue=0.0, saturation=0.0, luminance=0.33, color_family="neutral")

    sorted_items = sorted([neutral, blue, red], key=rainbow_sort_key)
    assert [c.color_family for c in sorted_items] == ["red", "blue", "neutral"]
