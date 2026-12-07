"""Unit tests for minimalist vinyl-style poster generation."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.models import AlbumItem, ColorInfo, TrackItem
from app.services.poster_service import POSTER_HEIGHT, POSTER_WIDTH, generate_poster_png


def _cover_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (640, 640), (190, 45, 70)).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.parametrize("theme", ["paper", "dark", "tinted"])
def test_poster_generation_all_themes(theme):
    album = AlbumItem(
        id="alb_1",
        name="Un Verano Sin Ti (Edición Especial Muy Larga Para Probar Ajuste)",
        artist="Bad Bunny",
        release_date="2022-05-06",
        total_tracks=23,
        cover_url="/api/albums/alb_1/cover",
        source="spotify",
        colors=ColorInfo(
            dominant_hex="#BE2D46",
            palette=["#BE2D46", "#E5B43C", "#2A72B5", "#1F2024", "#F4EAE0"],
            hue=350.0,
            saturation=0.75,
            luminance=0.35,
            color_family="red",
        ),
        tracks=[TrackItem(number=i, name=f"Track Number {i}") for i in range(1, 13)],
    )

    png_bytes = generate_poster_png(
        album=album,
        cover_bytes=_cover_bytes(),
        theme=theme,
        show_palette_hex=True,
    )
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.size == (POSTER_WIDTH, POSTER_HEIGHT)
