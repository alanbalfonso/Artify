"""Unit tests for library_service (sanitization, UTF-8 metadata, local scan, ZIP packaging)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from PIL import Image

from app.config import Settings
from app.models import AlbumItem
from app.services.library_service import (
    build_covers_zip,
    load_metadata,
    parse_album_and_artist,
    sanitize_filename,
    save_metadata,
    scan_local_albums,
)


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        root_dir=tmp_path,
        downloads_dir=tmp_path / "downloads",
        metadata_file=tmp_path / "image_metadata.json",
        data_dir=tmp_path / "data",
        client_id="cid",
        client_secret="csec",
        redirect_uri="http://127.0.0.1:8000/api/auth/callback",
        frontend_url="http://127.0.0.1:5173",
        scope="user-library-read",
    )


def _sample_jpg_bytes(color: tuple[int, int, int] = (200, 40, 80)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 120), color).save(buf, format="JPEG")
    return buf.getvalue()


def test_sanitize_filename_handles_invalid_chars_and_reserved_names():
    assert sanitize_filename("FERXXO (VOL 1: M.O.R) - Feid.jpg") == "FERXXO (VOL 1- M.O.R) - Feid.jpg"
    assert sanitize_filename("CON.jpg") == "_CON.jpg"
    assert sanitize_filename("Album?*.jpg ") == "Album--.jpg"


def test_parse_album_and_artist_with_internal_hyphens():
    album, artist = parse_album_and_artist("MUSIC - SORRY 4 DA WAIT - Playboi Carti.jpg")
    assert album == "MUSIC - SORRY 4 DA WAIT"
    assert artist == "Playboi Carti"


def test_utf8_metadata_roundtrip_and_local_scan(tmp_path: Path):
    settings = _make_settings(tmp_path)
    settings.downloads_dir.mkdir(parents=True)
    img_path = settings.downloads_dir / "浮遊空間 - Tomoko Aran.jpg"
    img_path.write_bytes(_sample_jpg_bytes((40, 120, 220)))

    save_metadata(
        settings.metadata_file,
        {"浮遊空間 - Tomoko Aran.jpg": {"original_name": "浮遊空間 - Tomoko Aran.jpg"}},
    )
    loaded = load_metadata(settings.metadata_file)
    assert "浮遊空間 - Tomoko Aran.jpg" in loaded

    albums = scan_local_albums(settings)
    assert len(albums) == 1
    assert albums[0].name == "浮遊空間"
    assert albums[0].artist == "Tomoko Aran"
    assert albums[0].colors is not None
    assert 1 <= len(albums[0].colors.palette) <= 5


def test_build_covers_zip_packages_covers_and_deduplicates_names(tmp_path: Path):
    settings = _make_settings(tmp_path)
    albums = [
        AlbumItem(
            id="alb_1",
            name="Same Album",
            artist="Artist",
            cover_url="/api/albums/alb_1/cover",
            source="spotify",
        ),
        AlbumItem(
            id="alb_2",
            name="Same Album",
            artist="Artist",
            cover_url="/api/albums/alb_2/cover",
            source="spotify",
        ),
        AlbumItem(
            id="alb_3",
            name="Special: Title?",
            artist="Someone",
            cover_url="/api/albums/alb_3/cover",
            source="spotify",
        ),
    ]
    img_bytes = _sample_jpg_bytes((10, 180, 90))
    zip_bytes = build_covers_zip(albums, lambda _: img_bytes)

    # Does not write anything into downloads/
    assert not settings.downloads_dir.exists()

    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert names == [
            "Same Album - Artist.jpg",
            "Same Album - Artist (2).jpg",
            "Special- Title- - Someone.jpg",
        ]
        for name in names:
            assert zf.read(name) == img_bytes
