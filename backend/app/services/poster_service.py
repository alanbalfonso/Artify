"""Minimalist vinyl-style editorial album poster generator (1200x1800 PNG)."""

from __future__ import annotations

import io
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.models import AlbumItem, PosterTheme
from app.services.collage_service import load_font
from app.services.color_service import extract_colors_from_bytes, hex_to_rgb, relative_luminance

POSTER_WIDTH = 1200
POSTER_HEIGHT = 1800


def _blend_rgb(base: tuple[int, int, int], target: tuple[int, int, int], ratio: float) -> tuple[int, int, int]:
    return tuple(int(base[i] * (1.0 - ratio) + target[i] * ratio) for i in range(3))


def _resolve_theme_colors(theme: PosterTheme, dominant_hex: str) -> dict[str, tuple[int, int, int]]:
    if theme == "dark":
        return {
            "bg": (16, 16, 20),
            "ink": (245, 245, 247),
            "muted": (156, 158, 170),
            "rule": (46, 48, 58),
            "accent": hex_to_rgb(dominant_hex),
        }
    if theme == "tinted":
        dom = hex_to_rgb(dominant_hex)
        lum = relative_luminance(dom)
        if lum > 0.55:
            bg = _blend_rgb(dom, (245, 242, 236), 0.58)
        else:
            bg = _blend_rgb(dom, (14, 14, 18), 0.62)
        bg_lum = relative_luminance(bg)
        is_light = bg_lum > 0.48
        return {
            "bg": bg,
            "ink": (18, 18, 22) if is_light else (246, 246, 248),
            "muted": (78, 78, 86) if is_light else (188, 190, 202),
            "rule": (165, 162, 156) if is_light else (72, 74, 86),
            "accent": dom,
        }
    # "paper"
    return {
        "bg": (244, 241, 234),
        "ink": (22, 22, 24),
        "muted": (108, 105, 99),
        "rule": (208, 203, 193),
        "accent": hex_to_rgb(dominant_hex),
    }


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont | ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int = 2,
) -> list[str]:
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
    else:
        lines.append(current)

    if len(lines) > max_lines:
        lines = lines[:max_lines]

    # Truncate last line with ellipsis if still overflowing
    last = lines[-1]
    if draw.textlength(last, font=font) > max_width:
        while last and draw.textlength(last + "…", font=font) > max_width:
            last = last[:-1]
        lines[-1] = (last + "…") if last else "…"
    return lines


def _fit_title_font(
    draw: ImageDraw.ImageDraw,
    title: str,
    max_width: int,
) -> tuple[ImageFont.ImageFont | ImageFont.FreeTypeFont, list[str]]:
    for size in (64, 54, 46, 38):
        font = load_font(size, bold=True)
        lines = _wrap_text(draw, title, font, max_width, max_lines=2)
        if len(lines) == 1 or size <= 46:
            return font, lines
    font = load_font(36, bold=True)
    return font, _wrap_text(draw, title, font, max_width, max_lines=2)


def generate_poster_png(
    album: AlbumItem,
    cover_bytes: bytes,
    theme: PosterTheme = "paper",
    custom_title: Optional[str] = None,
    custom_artist: Optional[str] = None,
    custom_year: Optional[str] = None,
    custom_tracks: Optional[list[str]] = None,
    show_palette_hex: bool = True,
) -> bytes:
    """Render a 1200x1800 minimalist vinyl-style poster PNG."""
    colors = album.colors or extract_colors_from_bytes(cover_bytes)
    palette = colors.palette or [colors.dominant_hex]
    palette = (palette + [colors.dominant_hex] * 5)[:5]

    tokens = _resolve_theme_colors(theme, colors.dominant_hex)
    canvas = Image.new("RGB", (POSTER_WIDTH, POSTER_HEIGHT), tokens["bg"])
    draw = ImageDraw.Draw(canvas)

    margin_x = 80
    content_w = POSTER_WIDTH - margin_x * 2  # 1040 px

    title_text = (custom_title or album.name).strip() or "Sin título"
    artist_text = (custom_artist or album.artist).strip() or "Artista desconocido"
    raw_year = custom_year if custom_year is not None else (album.release_date or "")
    year_text = raw_year.strip()[:4] if raw_year.strip() else "EDICIÓN DIGITAL"

    # Header bar
    header_y = 64
    header_font = load_font(22, bold=True)
    meta_font = load_font(20, bold=False)
    draw.text((margin_x, header_y), artist_text.upper(), font=header_font, fill=tokens["ink"])

    right_meta = year_text.upper()
    if album.total_tracks and not custom_tracks:
        right_meta = f"{right_meta}  ·  {album.total_tracks} TRACKS"
    meta_w = draw.textlength(right_meta, font=meta_font)
    draw.text((POSTER_WIDTH - margin_x - meta_w, header_y + 2), right_meta, font=meta_font, fill=tokens["muted"])

    draw.line([(margin_x, 108), (POSTER_WIDTH - margin_x, 108)], fill=tokens["rule"], width=2)

    # Square album cover (1040x1040)
    cover_y = 132
    cover_size = content_w
    with Image.open(io.BytesIO(cover_bytes)) as src:
        fitted = ImageOps.fit(src.convert("RGB"), (cover_size, cover_size), method=Image.Resampling.LANCZOS)
    canvas.paste(fitted, (margin_x, cover_y))
    draw.rectangle(
        [margin_x, cover_y, margin_x + cover_size, cover_y + cover_size],
        outline=tokens["rule"],
        width=2,
    )

    # 5-swatch palette strip
    swatch_y = cover_y + cover_size + 28
    swatch_gap = 12
    swatch_w = (content_w - swatch_gap * 4) // 5
    swatch_h = 34
    hex_font = load_font(15, bold=False)

    for i, hex_code in enumerate(palette):
        sx = margin_x + i * (swatch_w + swatch_gap)
        draw.rectangle(
            [sx, swatch_y, sx + swatch_w, swatch_y + swatch_h],
            fill=hex_to_rgb(hex_code),
            outline=tokens["rule"],
            width=1,
        )
        if show_palette_hex:
            draw.text((sx, swatch_y + swatch_h + 7), hex_code.upper(), font=hex_font, fill=tokens["muted"])

    # Album title
    title_y = swatch_y + swatch_h + (36 if show_palette_hex else 22)
    title_font, title_lines = _fit_title_font(draw, title_text, content_w)
    line_height = int(getattr(title_font, "size", 48) * 1.15)
    for idx, line in enumerate(title_lines):
        draw.text((margin_x, title_y + idx * line_height), line, font=title_font, fill=tokens["ink"])

    after_title_y = title_y + len(title_lines) * line_height + 10
    sub_font = load_font(22, bold=False)
    draw.text((margin_x, after_title_y), artist_text, font=sub_font, fill=tokens["muted"])

    rule2_y = after_title_y + 42
    draw.line([(margin_x, rule2_y), (POSTER_WIDTH - margin_x, rule2_y)], fill=tokens["rule"], width=2)

    # Tracklist (2 columns)
    tracks: list[str] = []
    if custom_tracks is not None:
        tracks = [t.strip() for t in custom_tracks if t.strip()]
    elif album.tracks:
        tracks = [t.name for t in album.tracks]

    track_area_top = rule2_y + 22
    footer_y = POSTER_HEIGHT - 72
    track_font = load_font(19, bold=False)
    track_num_font = load_font(18, bold=True)

    if tracks:
        max_rows_per_col = max(1, (footer_y - track_area_top - 16) // 30)
        max_display = max_rows_per_col * 2
        shown = tracks[:max_display]
        half = (len(shown) + 1) // 2
        col_w = (content_w - 48) // 2

        for idx, track_name in enumerate(shown):
            col = 0 if idx < half else 1
            row = idx if idx < half else idx - half
            tx = margin_x + col * (col_w + 48)
            ty = track_area_top + row * 30
            num_str = f"{idx + 1:02d}"
            draw.text((tx, ty), num_str, font=track_num_font, fill=tokens["muted"])

            name_x = tx + 38
            avail_tw = col_w - 42
            trimmed = track_name
            if draw.textlength(trimmed, font=track_font) > avail_tw:
                while trimmed and draw.textlength(trimmed + "…", font=track_font) > avail_tw:
                    trimmed = trimmed[:-1]
                trimmed = (trimmed + "…") if trimmed else "…"
            draw.text((name_x, ty), trimmed, font=track_font, fill=tokens["ink"])
    else:
        empty_note = "EDICIÓN DE COLECCIÓN  ·  ARTE MUSICAL PRESERVADO"
        draw.text((margin_x, track_area_top + 6), empty_note, font=load_font(18, bold=False), fill=tokens["muted"])

    # Footer
    draw.line([(margin_x, footer_y - 16), (POSTER_WIDTH - margin_x, footer_y - 16)], fill=tokens["rule"], width=1)
    footer_font = load_font(16, bold=True)
    draw.text((margin_x, footer_y), "ARTIFY STUDIO", font=footer_font, fill=tokens["muted"])
    right_brand = "PRESERVING ALBUM ART"
    rw = draw.textlength(right_brand, font=footer_font)
    draw.text((POSTER_WIDTH - margin_x - rw, footer_y), right_brand, font=footer_font, fill=tokens["muted"])

    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()
