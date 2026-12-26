"""Common font loading, color blending, text wrapping, and duration helpers."""

from __future__ import annotations

from functools import lru_cache

from PIL import ImageDraw, ImageFont

FontType = ImageFont.ImageFont | ImageFont.FreeTypeFont


@lru_cache(maxsize=64)
def load_font(size: int, bold: bool = False) -> FontType:
    """Load a crisp TrueType font across Windows, macOS, and Linux with caching."""
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def blend_rgb(
    base: tuple[int, int, int],
    target: tuple[int, int, int],
    ratio: float,
) -> tuple[int, int, int]:
    """Linearly interpolate two RGB tuples."""
    return (
        int(base[0] * (1.0 - ratio) + target[0] * ratio),
        int(base[1] * (1.0 - ratio) + target[1] * ratio),
        int(base[2] * (1.0 - ratio) + target[2] * ratio),
    )


def truncate_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: FontType,
    max_width: int,
) -> str:
    """Truncate text with an ellipsis so it fits within max_width pixels."""
    if draw.textlength(text, font=font) <= max_width:
        return text
    trimmed = text
    while trimmed and draw.textlength(trimmed + "…", font=font) > max_width:
        trimmed = trimmed[:-1]
    return (trimmed + "…") if trimmed else "…"


def wrap_paragraph(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: FontType,
    max_width: int,
) -> list[str]:
    """Wrap a paragraph into lines not exceeding max_width pixels."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def wrap_title(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: FontType,
    max_width: int,
    max_lines: int = 2,
) -> list[str]:
    """Wrap a title into at most max_lines, truncating overflow with ellipsis."""
    lines = wrap_paragraph(draw, text, font, max_width)
    if not lines:
        return [""]
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    kept[-1] = truncate_text(draw, kept[-1] + " …", font, max_width)
    return kept


def format_duration_ms(ms: int | None) -> str | None:
    """Format milliseconds into M:SS or return None when unavailable."""
    if not ms or ms <= 0:
        return None
    total_sec = int(ms // 1000)
    mins = total_sec // 60
    secs = total_sec % 60
    return f"{mins}:{secs:02d}"


def parse_duration_to_seconds(label: str) -> int | None:
    """Parse an M:SS label into total seconds or return None when invalid."""
    parts = label.strip().split(":")
    if len(parts) != 2:
        return None
    try:
        mins = int(parts[0])
        secs = int(parts[1])
        if mins < 0 or secs < 0 or secs >= 60:
            return None
        return mins * 60 + secs
    except ValueError:
        return None
