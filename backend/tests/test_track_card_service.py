"""Unit tests for Track / Lyric Card PNG generation."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.models import AlbumItem, ColorInfo, TrackItem
from app.services.track_card_service import FORMAT_DIMENSIONS, generate_track_card_png


def _cover_bytes(rgb: tuple[int, int, int] = (52, 96, 175)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (640, 640), rgb).save(buf, format="JPEG")
    return buf.getvalue()


def _sample_album() -> AlbumItem:
    return AlbumItem(
        id="alb_tc_1",
        name="Debí Tirar Más Fotos",
        artist="Bad Bunny",
        release_date="2025-01-05",
        total_tracks=17,
        cover_url="/api/albums/alb_tc_1/cover",
        source="spotify",
        colors=ColorInfo(
            dominant_hex="#3460AF",
            palette=["#3460AF", "#E2B144", "#1F2937", "#48A878", "#F4EAE0"],
            hue=218.0,
            saturation=0.70,
            luminance=0.33,
            color_family="blue",
        ),
        tracks=[
            TrackItem(number=1, name="NUEVAYoL", duration_ms=183000),
            TrackItem(number=2, name="VOY A LLeVARTE PA PR", duration_ms=156000),
        ],
    )


@pytest.mark.parametrize("card_format,expected_size", list(FORMAT_DIMENSIONS.items()))
@pytest.mark.parametrize("theme", ["glass", "gradient", "minimal"])
@pytest.mark.parametrize(
    "lyrics",
    [
        "Quiero aprovechar cada segundo\nque la música se queda sonando,\ny guardar este color en la memoria.",
        None,
    ],
)
def test_track_card_generation_variants(card_format, expected_size, theme, lyrics):
    album = _sample_album()
    png_bytes = generate_track_card_png(
        album=album,
        cover_bytes=_cover_bytes(),
        card_format=card_format,
        theme=theme,
        track_name="NUEVAYoL",
        lyrics=lyrics,
        show_waveform=True,
        show_palette=True,
    )
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.size == expected_size


def test_track_card_lifts_very_dark_palette():
    album = _sample_album()
    album.colors = ColorInfo(
        dominant_hex="#090A0D",
        palette=["#090A0D", "#12131A", "#1C1E26", "#232530", "#0E0F14"],
        hue=225.0,
        saturation=0.25,
        luminance=0.04,
        color_family="neutral",
    )
    png_bytes = generate_track_card_png(
        album=album,
        cover_bytes=_cover_bytes((12, 14, 18)),
        card_format="square",
        theme="minimal",
        lyrics="Una línea nocturna en vinilo negro.",
        show_waveform=True,
        show_palette=False,
    )
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.size == (1080, 1080)
