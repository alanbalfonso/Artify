"""Unit tests for collage and wallpaper PNG generation."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.models import AlbumItem, ColorInfo
from app.services.collage_service import generate_collage_png


def _make_cover(rgb: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (300, 300), rgb).save(buf, format="JPEG")
    return buf.getvalue()


def _sample_albums() -> list[AlbumItem]:
    colors = [
        ((220, 40, 40), "red", 0.0),
        ((40, 200, 90), "green", 130.0),
        ((40, 90, 230), "blue", 225.0),
        ((235, 190, 40), "yellow", 48.0),
    ]
    albums = []
    for i, (rgb, fam, hue) in enumerate(colors):
        albums.append(
            AlbumItem(
                id=f"a_{i}",
                name=f"Album {i}",
                artist=f"Artist {i}",
                cover_url=f"/api/albums/a_{i}/cover",
                source="local",
                colors=ColorInfo(
                    dominant_hex="#{:02X}{:02X}{:02X}".format(*rgb),
                    hue=hue,
                    saturation=0.8,
                    luminance=0.5,
                    color_family=fam,  # type: ignore[arg-type]
                ),
            )
        )
    return albums


@pytest.mark.parametrize(
    "preset,expected_size",
    [
        ("grid_3x3", (1500, 1500)),
        ("grid_4x4", (1600, 1600)),
        ("grid_5x5", (2000, 2000)),
        ("wallpaper_16_9", (1920, 1080)),
        ("wallpaper_9_16", (1080, 1920)),
    ],
)
def test_collage_presets_output_exact_dimensions(preset, expected_size):
    albums = _sample_albums()
    cover_map = {
        "a_0": _make_cover((220, 40, 40)),
        "a_1": _make_cover((40, 200, 90)),
        "a_2": _make_cover((40, 90, 230)),
        "a_3": _make_cover((235, 190, 40)),
    }
    png_bytes = generate_collage_png(
        albums=albums,
        image_loader=lambda alb: cover_map[alb.id],
        preset=preset,
        order="color",
        gap=12,
        background_color="#0B0B0F",
        show_labels=True,
    )
    with Image.open(io.BytesIO(png_bytes)) as out:
        assert out.format == "PNG"
        assert out.size == expected_size


def test_collage_raises_when_empty():
    with pytest.raises(ValueError):
        generate_collage_png(albums=[], image_loader=lambda _: b"")
