"""Shareable Track / Lyric Card PNG generator using Pillow (1080x1080 & 1080x1920)."""

from __future__ import annotations

import colorsys
import hashlib
import io

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from app.schemas import AlbumItem, TrackCardFormat, TrackCardTheme
from app.services.color_service import extract_colors_from_bytes, hex_to_rgb, relative_luminance
from app.services.rendering.common import (
    FontType,
    blend_rgb,
    format_duration_ms,
    load_font,
    parse_duration_to_seconds,
    truncate_text,
    wrap_paragraph,
    wrap_title,
)

FORMAT_DIMENSIONS: dict[TrackCardFormat, tuple[int, int]] = {
    "square": (1080, 1080),
    "story": (1080, 1920),
}


def _pick_visible_accent(dominant_hex: str, palette: list[str]) -> tuple[int, int, int]:
    """Select a vibrant accent color and lift dark tones so accents pop on dark cards."""
    best_rgb = hex_to_rgb(dominant_hex)
    best_score = -1.0

    for hex_code in [dominant_hex, *palette]:
        rgb = hex_to_rgb(hex_code)
        _, sat, val = colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb))
        score = sat * 0.7 + val * 0.3
        if score > best_score:
            best_score = score
            best_rgb = rgb

    if relative_luminance(best_rgb) < 0.20:
        best_rgb = blend_rgb(best_rgb, (240, 242, 250), 0.45)

    return best_rgb


def _make_rounded_image(img: Image.Image, size: tuple[int, int], radius: int) -> Image.Image:
    """Resize/crop an image to size and apply anti-aliased rounded corners."""
    fitted = ImageOps.fit(img.convert("RGBA"), size, method=Image.Resampling.LANCZOS)
    mask_scale = 2
    mask = Image.new("L", (size[0] * mask_scale, size[1] * mask_scale), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        [0, 0, size[0] * mask_scale - 1, size[1] * mask_scale - 1],
        radius=radius * mask_scale,
        fill=255,
    )
    mask = mask.resize(size, Image.Resampling.LANCZOS)
    fitted.putalpha(mask)
    return fitted


def _build_gradient_background(
    size: tuple[int, int],
    palette: list[str],
) -> Image.Image:
    """Build a smooth 3-color diagonal gradient background from the album palette."""
    w, h = size
    c0 = hex_to_rgb(palette[0])
    c1 = hex_to_rgb(palette[1] if len(palette) > 1 else palette[0])
    c2 = hex_to_rgb(palette[2] if len(palette) > 2 else palette[-1])

    grid_w = 135
    grid_h = 135 if h == w else 240
    small = Image.new("RGB", (grid_w, grid_h))
    px = small.load()

    for y in range(grid_h):
        ty = y / max(1, grid_h - 1)
        for x in range(grid_w):
            tx = x / max(1, grid_w - 1)
            t = max(0.0, min(1.0, tx * 0.55 + ty * 0.45))
            if t < 0.5:
                u = t * 2.0
                rgb = blend_rgb(c0, c1, u)
            else:
                u = (t - 0.5) * 2.0
                rgb = blend_rgb(c1, c2, u)
            px[x, y] = rgb

    return small.resize((w, h), Image.Resampling.BICUBIC).convert("RGBA")


def _build_canvas_and_card(
    cover_img: Image.Image,
    size: tuple[int, int],
    card_box: tuple[int, int, int, int],
    theme: TrackCardTheme,
    dominant_hex: str,
    palette: list[str],
    accent_rgb: tuple[int, int, int],
) -> Image.Image:
    """Composite the themed background and translucent/opaque rounded card surface."""
    w, h = size
    radius = 44

    if theme == "glass":
        bg = ImageOps.fit(cover_img.convert("RGB"), (w, h), method=Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=52)).convert("RGBA")
        veil = Image.new("RGBA", (w, h), (10, 10, 16, 145))
        canvas = Image.alpha_composite(bg, veil)

        card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_layer)
        cd.rounded_rectangle(
            list(card_box),
            radius=radius,
            fill=(18, 18, 26, 178),
            outline=(255, 255, 255, 46),
            width=2,
        )
        canvas = Image.alpha_composite(canvas, card_layer)
        return canvas

    if theme == "gradient":
        bg = _build_gradient_background((w, h), palette)
        veil = Image.new("RGBA", (w, h), (8, 8, 14, 70))
        canvas = Image.alpha_composite(bg, veil)

        card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_layer)
        cd.rounded_rectangle(
            list(card_box),
            radius=radius,
            fill=(14, 14, 20, 218),
            outline=(*accent_rgb, 95),
            width=2,
        )
        canvas = Image.alpha_composite(canvas, card_layer)
        return canvas

    # "minimal": deep studio matte with subtle blurred radial ambient glow
    canvas = Image.new("RGBA", (w, h), (11, 11, 16, 255))
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    dom_rgb = hex_to_rgb(dominant_hex)
    glow_r = int(min(w, h) * 0.44)
    cx, cy = w // 2, (card_box[1] + card_box[3]) // 2
    gd.ellipse([cx - glow_r, cy - glow_r, cx + glow_r, cy + glow_r], fill=(*dom_rgb, 90))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=96))
    canvas = Image.alpha_composite(canvas, glow_layer)

    card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card_layer)
    cd.rounded_rectangle(
        list(card_box),
        radius=radius,
        fill=(20, 20, 28, 255),
        outline=(48, 50, 64, 255),
        width=2,
    )
    canvas = Image.alpha_composite(canvas, card_layer)
    return canvas


def _fit_lyrics_text(
    draw: ImageDraw.ImageDraw,
    raw_lyrics: str,
    max_width: int,
    max_lines: int,
) -> tuple[FontType, list[str]]:
    """Preserve user line breaks and choose the largest legible bold font size."""
    paragraphs = [ln.strip() for ln in raw_lyrics.splitlines()]
    # Collapse leading/trailing empty lines while keeping intentional inner breaks
    while paragraphs and not paragraphs[0]:
        paragraphs.pop(0)
    while paragraphs and not paragraphs[-1]:
        paragraphs.pop()

    for size in (44, 38, 33, 28):
        font = load_font(size, bold=True)
        wrapped: list[str] = []
        for para in paragraphs:
            if not para:
                wrapped.append("")
                continue
            wrapped.extend(wrap_paragraph(draw, para, font, max_width))
        if len(wrapped) <= max_lines:
            return font, wrapped

    font = load_font(28, bold=True)
    wrapped = []
    for para in paragraphs:
        if not para:
            wrapped.append("")
            continue
        wrapped.extend(wrap_paragraph(draw, para, font, max_width))
    kept = wrapped[:max_lines]
    if kept:
        kept[-1] = truncate_text(draw, kept[-1] + "…", font, max_width)
    return font, kept


def _resolve_timestamps(
    album: AlbumItem,
    resolved_track_name: str,
    timestamp_current: str | None,
    duration_label: str | None,
) -> tuple[str, str]:
    matched_track = next(
        (t for t in album.tracks if t.name.strip().casefold() == resolved_track_name.strip().casefold()),
        None,
    )
    resolved_duration = (duration_label or "").strip()
    if not resolved_duration and matched_track and matched_track.duration_ms:
        resolved_duration = format_duration_ms(matched_track.duration_ms) or ""
    if not resolved_duration:
        resolved_duration = "3:30"

    resolved_current = (timestamp_current or "").strip()
    if not resolved_current:
        total_sec = parse_duration_to_seconds(resolved_duration)
        if total_sec is not None and total_sec > 0:
            cur_sec = max(1, int(total_sec * 0.38))
            resolved_current = f"{cur_sec // 60}:{cur_sec % 60:02d}"
        else:
            resolved_current = "1:18"

    return resolved_current, resolved_duration


def _draw_waveform(
    canvas: Image.Image,
    x0: int,
    y_center: int,
    width: int,
    seed_text: str,
    accent_rgb: tuple[int, int, int],
    timestamp_current: str,
    duration_label: str,
) -> None:
    """Draw a deterministic 44-bar capsule waveform with progress timestamps."""
    bar_count = 44
    digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
    raw_heights = [14 + (digest[i % len(digest)] % 41) for i in range(bar_count)]

    # Smooth adjacent heights slightly for an organic audio contour
    heights: list[int] = []
    for i in range(bar_count):
        prev_h = raw_heights[max(0, i - 1)]
        cur_h = raw_heights[i]
        next_h = raw_heights[min(bar_count - 1, i + 1)]
        smoothed = int(prev_h * 0.22 + cur_h * 0.56 + next_h * 0.22)
        heights.append(max(12, min(54, smoothed)))

    step = width / max(1, bar_count)
    bar_w = max(6, int(step * 0.54))
    cur_sec = parse_duration_to_seconds(timestamp_current)
    total_sec = parse_duration_to_seconds(duration_label)
    if cur_sec is not None and total_sec is not None and total_sec > 0:
        ratio = max(0.06, min(0.96, cur_sec / total_sec))
    else:
        ratio = 0.38
    active_count = max(1, int(round(bar_count * ratio)))

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for i, bh in enumerate(heights):
        bx = x0 + int(i * step + (step - bar_w) / 2)
        by0 = y_center - bh // 2
        by1 = y_center + bh // 2
        color = (*accent_rgb, 245) if i < active_count else (255, 255, 255, 58)
        ld.rounded_rectangle([bx, by0, bx + bar_w, by1], radius=bar_w // 2, fill=color)

    ts_font = load_font(19, bold=False)
    ts_y = y_center + 38
    ld.text((x0, ts_y), timestamp_current, font=ts_font, fill=(194, 196, 210, 230))
    dur_w = ld.textlength(duration_label, font=ts_font)
    ld.text((x0 + width - dur_w, ts_y), duration_label, font=ts_font, fill=(142, 144, 164, 220))

    canvas.alpha_composite(layer)


def _draw_footer(
    canvas: Image.Image,
    x0: int,
    x1: int,
    rule_y: int,
    palette: list[str],
    show_palette: bool,
) -> None:
    """Draw horizontal rule, optional 5-color palette pills, and brand watermark."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.line([(x0, rule_y), (x1, rule_y)], fill=(255, 255, 255, 36), width=2)

    footer_cy = rule_y + 38
    if show_palette:
        pill_w = 42
        pill_h = 16
        gap = 10
        for idx, hex_code in enumerate(palette[:5]):
            px = x0 + idx * (pill_w + gap)
            ld.rounded_rectangle(
                [px, footer_cy - pill_h // 2, px + pill_w, footer_cy + pill_h // 2],
                radius=pill_h // 2,
                fill=(*hex_to_rgb(hex_code), 240),
                outline=(255, 255, 255, 50),
                width=1,
            )

    brand_font = load_font(17, bold=True)
    brand_text = "ARTIFY STUDIO"
    bw = ld.textlength(brand_text, font=brand_font)
    ld.text((x1 - bw, footer_cy - 10), brand_text, font=brand_font, fill=(166, 168, 184, 220))

    canvas.alpha_composite(layer)


def generate_track_card_png(
    album: AlbumItem,
    cover_bytes: bytes,
    card_format: TrackCardFormat = "square",
    theme: TrackCardTheme = "glass",
    track_name: str | None = None,
    artist_name: str | None = None,
    album_name: str | None = None,
    lyrics: str | None = None,
    timestamp_current: str | None = None,
    duration_label: str | None = None,
    show_waveform: bool = True,
    show_palette: bool = True,
) -> bytes:
    """Render a high-resolution Track or Lyric Card PNG (1080x1080 or 1080x1920)."""
    size = FORMAT_DIMENSIONS[card_format]
    width, height = size

    colors = album.colors or extract_colors_from_bytes(cover_bytes)
    palette = colors.palette or [colors.dominant_hex]
    palette = (palette + [colors.dominant_hex] * 5)[:5]
    accent_rgb = _pick_visible_accent(colors.dominant_hex, palette)

    # Card bounds
    card_x0, card_x1 = 76, 1004
    card_y0, card_y1 = (76, 1004) if card_format == "square" else (320, 1600)
    card_box = (card_x0, card_y0, card_x1, card_y1)
    inner_pad = 56
    content_x0 = card_x0 + inner_pad  # 132
    content_x1 = card_x1 - inner_pad  # 948
    content_w = content_x1 - content_x0  # 816

    with Image.open(io.BytesIO(cover_bytes)) as src_img:
        cover_rgb = src_img.convert("RGB")
        canvas = _build_canvas_and_card(
            cover_img=cover_rgb,
            size=size,
            card_box=card_box,
            theme=theme,
            dominant_hex=colors.dominant_hex,
            palette=palette,
            accent_rgb=accent_rgb,
        )

        # Resolve display metadata
        default_track = album.tracks[0].name if album.tracks else album.name
        resolved_track = (track_name or "").strip() or default_track
        resolved_artist = (artist_name or "").strip() or album.artist
        resolved_album = (album_name or "").strip() or album.name
        year_str = (album.release_date or "").strip()[:4]
        album_meta = f"{resolved_album} · {year_str}" if year_str else resolved_album

        cur_ts, dur_ts = _resolve_timestamps(album, resolved_track, timestamp_current, duration_label)
        cleaned_lyrics = (lyrics or "").strip()

        footer_rule_y = card_y1 - 102
        waveform_center_y = footer_rule_y - 98
        text_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(text_layer)

        if cleaned_lyrics:
            # --- Lyric Card Layout ---
            thumb_size = 144 if card_format == "square" else 164
            thumb_x, thumb_y = content_x0, card_y0 + inner_pad
            thumb = _make_rounded_image(cover_rgb, (thumb_size, thumb_size), radius=24)
            canvas.alpha_composite(thumb, (thumb_x, thumb_y))
            border_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(border_layer).rounded_rectangle(
                [thumb_x, thumb_y, thumb_x + thumb_size, thumb_y + thumb_size],
                radius=24,
                outline=(255, 255, 255, 42),
                width=2,
            )
            canvas.alpha_composite(border_layer)

            meta_x = thumb_x + thumb_size + 28
            meta_max_w = content_x1 - meta_x
            title_font = load_font(34 if card_format == "square" else 36, bold=True)
            artist_font = load_font(24, bold=False)
            album_font = load_font(20, bold=False)

            title_lines = wrap_title(draw, resolved_track, title_font, meta_max_w, max_lines=2)
            title_lh = int(getattr(title_font, "size", 34) * 1.18)
            total_meta_h = len(title_lines) * title_lh + 6 + 30 + 6 + 26
            meta_y = thumb_y + max(0, (thumb_size - total_meta_h) // 2)

            for i, line in enumerate(title_lines):
                draw.text((meta_x, meta_y + i * title_lh), line, font=title_font, fill=(246, 246, 250, 255))
            after_title_y = meta_y + len(title_lines) * title_lh + 6
            draw.text(
                (meta_x, after_title_y),
                truncate_text(draw, resolved_artist, artist_font, meta_max_w),
                font=artist_font,
                fill=(194, 196, 210, 240),
            )
            draw.text(
                (meta_x, after_title_y + 34),
                truncate_text(draw, album_meta, album_font, meta_max_w),
                font=album_font,
                fill=(142, 144, 164, 225),
            )

            # Center hero quote section
            quote_top = thumb_y + thumb_size + 40
            quote_bottom = (waveform_center_y - 52) if show_waveform else (footer_rule_y - 34)
            avail_h = max(120, quote_bottom - quote_top)

            max_lyric_lines = 6 if card_format == "square" else 8
            lyric_max_w = content_w - 34
            lyric_font, lyric_lines = _fit_lyrics_text(draw, cleaned_lyrics, lyric_max_w, max_lyric_lines)
            lyric_size = int(getattr(lyric_font, "size", 36))
            lyric_lh = int(lyric_size * 1.28)
            quote_block_h = len(lyric_lines) * lyric_lh
            quote_start_y = quote_top + max(0, (avail_h - quote_block_h) // 2)

            # Subtle vertical accent bar + opening quote glyph
            bar_top = max(quote_top, quote_start_y - 4)
            bar_bot = min(quote_bottom, quote_start_y + quote_block_h - 6)
            if bar_bot > bar_top:
                draw.rounded_rectangle(
                    [content_x0, bar_top, content_x0 + 8, bar_bot],
                    radius=4,
                    fill=(*accent_rgb, 245),
                )

            open_quote_font = load_font(76, bold=True)
            draw.text(
                (content_x0 + 28, max(quote_top - 22, quote_start_y - 68)),
                "“",
                font=open_quote_font,
                fill=(*accent_rgb, 185),
            )

            for i, line in enumerate(lyric_lines):
                if line:
                    draw.text(
                        (content_x0 + 30, quote_start_y + i * lyric_lh),
                        line,
                        font=lyric_font,
                        fill=(250, 250, 252, 255),
                    )
        else:
            # --- Spotlight / Now Playing Layout ---
            cover_size = 430 if card_format == "square" else 560
            cover_x = (width - cover_size) // 2
            cover_y = card_y0 + (inner_pad if card_format == "square" else 110)

            rounded_cover = _make_rounded_image(cover_rgb, (cover_size, cover_size), radius=32)
            canvas.alpha_composite(rounded_cover, (cover_x, cover_y))
            border_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(border_layer).rounded_rectangle(
                [cover_x, cover_y, cover_x + cover_size, cover_y + cover_size],
                radius=32,
                outline=(255, 255, 255, 48),
                width=2,
            )
            canvas.alpha_composite(border_layer)

            info_top = cover_y + cover_size + (38 if card_format == "square" else 64)
            title_font = load_font(40, bold=True)
            artist_font = load_font(26, bold=False)
            album_font = load_font(21, bold=False)

            title_lines = wrap_title(draw, resolved_track, title_font, content_w, max_lines=2)
            title_lh = int(getattr(title_font, "size", 40) * 1.16)
            for i, line in enumerate(title_lines):
                lw = draw.textlength(line, font=title_font)
                draw.text(
                    ((width - lw) / 2, info_top + i * title_lh),
                    line,
                    font=title_font,
                    fill=(248, 248, 252, 255),
                )

            after_title_y = info_top + len(title_lines) * title_lh + 12
            artist_str = truncate_text(draw, resolved_artist, artist_font, content_w)
            aw = draw.textlength(artist_str, font=artist_font)
            draw.text(((width - aw) / 2, after_title_y), artist_str, font=artist_font, fill=(198, 200, 214, 242))

            album_str = truncate_text(draw, album_meta, album_font, content_w)
            albw = draw.textlength(album_str, font=album_font)
            draw.text(((width - albw) / 2, after_title_y + 38), album_str, font=album_font, fill=(142, 144, 164, 225))

        canvas.alpha_composite(text_layer)

        if show_waveform:
            _draw_waveform(
                canvas=canvas,
                x0=content_x0,
                y_center=waveform_center_y,
                width=content_w,
                seed_text=f"{album.id}:{resolved_track}",
                accent_rgb=accent_rgb,
                timestamp_current=cur_ts,
                duration_label=dur_ts,
            )

        _draw_footer(
            canvas=canvas,
            x0=content_x0,
            x1=content_x1,
            rule_y=footer_rule_y,
            palette=palette,
            show_palette=show_palette,
        )

        out = io.BytesIO()
        canvas.convert("RGB").save(out, format="PNG", optimize=True)
        return out.getvalue()
