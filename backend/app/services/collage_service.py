"""High-resolution collage and wallpaper generator using Pillow."""

from __future__ import annotations

import io
import math
import random
from typing import Callable

from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.models import AlbumItem, CollageOrder, CollagePreset
from app.services.color_service import hex_to_rgb, rainbow_sort_key


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Load a crisp TrueType font across Windows, macOS, and Linux with safe fallback."""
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


def _grid_dimensions(preset: CollagePreset, album_count: int) -> tuple[int, int, int, int]:
    """Return (canvas_w, canvas_h, cols, rows) for the requested preset."""
    if preset == "grid_3x3":
        return (1500, 1500, 3, 3)
    if preset == "grid_4x4":
        return (1600, 1600, 4, 4)
    if preset == "grid_5x5":
        return (2000, 2000, 5, 5)
    if preset == "wallpaper_16_9":
        if album_count <= 8:
            return (1920, 1080, 4, 2)
        if album_count <= 18:
            return (1920, 1080, 6, 3)
        return (1920, 1080, 8, 4)
    # wallpaper_9_16
    if album_count <= 8:
        return (1080, 1920, 2, 4)
    if album_count <= 15:
        return (1080, 1920, 3, 5)
    return (1080, 1920, 4, 7)


def sort_albums_for_collage(albums: list[AlbumItem], order: CollageOrder) -> list[AlbumItem]:
    """Order albums according to the chosen collage ordering strategy."""
    items = list(albums)
    if order == "color":
        return sorted(items, key=lambda a: rainbow_sort_key(a.colors))
    if order == "brightness":
        return sorted(items, key=lambda a: a.colors.luminance if a.colors else 0.0)
    if order == "random":
        random.shuffle(items)
        return items
    return items


def _truncate_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> str:
    if draw.textlength(text, font=font) <= max_width:
        return text
    ellipsis = "…"
    trimmed = text
    while trimmed and draw.textlength(trimmed + ellipsis, font=font) > max_width:
        trimmed = trimmed[:-1]
    return (trimmed + ellipsis) if trimmed else ellipsis


def generate_collage_png(
    albums: list[AlbumItem],
    image_loader: Callable[[AlbumItem], bytes],
    preset: CollagePreset = "grid_3x3",
    order: CollageOrder = "color",
    gap: int = 12,
    background_color: str = "#0B0B0F",
    show_labels: bool = False,
) -> bytes:
    """Render a high-resolution PNG collage or wallpaper from album covers."""
    if not albums:
        raise ValueError("No hay álbumes disponibles para generar el collage.")

    ordered = sort_albums_for_collage(albums, order)
    canvas_w, canvas_h, cols, rows = _grid_dimensions(preset, len(ordered))
    total_cells = cols * rows

    # Cycle gracefully if there are fewer albums than cells
    selected: list[AlbumItem] = [ordered[i % len(ordered)] for i in range(total_cells)]

    bg_rgb = hex_to_rgb(background_color)
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (*bg_rgb, 255))

    outer_pad = gap
    avail_w = canvas_w - outer_pad * 2 - gap * (cols - 1)
    avail_h = canvas_h - outer_pad * 2 - gap * (rows - 1)
    cell_w = max(32, avail_w // cols)
    cell_h = max(32, avail_h // rows)

    # Center grid neatly if rounding leaves spare pixels
    grid_total_w = cols * cell_w + (cols - 1) * gap
    grid_total_h = rows * cell_h + (rows - 1) * gap
    start_x = (canvas_w - grid_total_w) // 2
    start_y = (canvas_h - grid_total_h) // 2

    title_font = load_font(max(13, int(cell_w * 0.055)), bold=True)
    artist_font = load_font(max(11, int(cell_w * 0.044)), bold=False)

    for idx, album in enumerate(selected):
        row = idx // cols
        col = idx % cols
        x = start_x + col * (cell_w + gap)
        y = start_y + row * (cell_h + gap)

        try:
            raw_bytes = image_loader(album)
            with Image.open(io.BytesIO(raw_bytes)) as src:
                tile = ImageOps.fit(
                    src.convert("RGBA"),
                    (cell_w, cell_h),
                    method=Image.Resampling.LANCZOS,
                )
        except Exception:
            fallback_rgb = hex_to_rgb(album.colors.dominant_hex) if album.colors else (34, 34, 42)
            tile = Image.new("RGBA", (cell_w, cell_h), (*fallback_rgb, 255))

        if show_labels:
            overlay_h = max(38, int(cell_h * 0.24))
            overlay = Image.new("RGBA", (cell_w, overlay_h), (0, 0, 0, 0))
            ov_draw = ImageDraw.Draw(overlay)
            for row_px in range(overlay_h):
                alpha = int(205 * (row_px / max(1, overlay_h - 1)) ** 0.85)
                ov_draw.line([(0, row_px), (cell_w, row_px)], fill=(8, 8, 12, alpha))

            tile.alpha_composite(overlay, (0, cell_h - overlay_h))
            tile_draw = ImageDraw.Draw(tile)
            pad_text = max(8, int(cell_w * 0.04))
            max_tw = cell_w - pad_text * 2
            title_txt = _truncate_text(tile_draw, album.name, title_font, max_tw)
            artist_txt = _truncate_text(tile_draw, album.artist, artist_font, max_tw)
            tile_draw.text(
                (pad_text, cell_h - overlay_h + max(6, int(overlay_h * 0.22))),
                title_txt,
                font=title_font,
                fill=(255, 255, 255, 245),
            )
            tile_draw.text(
                (pad_text, cell_h - overlay_h + max(20, int(overlay_h * 0.56))),
                artist_txt,
                font=artist_font,
                fill=(215, 215, 224, 225),
            )

        canvas.alpha_composite(tile, (x, y))

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
