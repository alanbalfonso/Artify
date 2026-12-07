"""Unit tests for library_service (sanitization, UTF-8 metadata, pagination-safe sync)."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app.config import Settings
from app.models import AlbumItem
from app.services.library_service import (
    download_cover,
    load_metadata,
    parse_album_and_artist,
    sanitize_filename,
    save_metadata,
    scan_local_albums,
    sync_albums_to_disk,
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
    assert sanitize_filename('FERXXO (VOL 1: M.O.R) - Feid.jpg') == "FERXXO (VOL 1- M.O.R) - Feid.jpg"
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


def test_sync_preserves_more_than_25_albums_and_updates_changed_cover(tmp_path: Path):
    settings = _make_settings(tmp_path)
    albums = [
        AlbumItem(
            id=f"alb_{i}",
            name=f"Album {i}",
            artist="Artist",
            cover_url=f"/api/albums/alb_{i}/cover",
            remote_cover_url=f"https://example.com/cover_{i}_v1.jpg",
            source="spotify",
        )
        for i in range(60)
    ]

    with patch("app.services.library_service.requests.get") as mock_get:
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = _sample_jpg_bytes((10, 180, 90))
        mock_get.return_value.raise_for_status = lambda: None

        res = sync_albums_to_disk(settings, albums, prune_removed=True)
        assert res.downloaded == 60
        assert res.removed == 0
        assert len(list(settings.downloads_dir.glob("*.jpg"))) == 60

        # Re-syncing identical URLs skips all
        res2 = sync_albums_to_disk(settings, albums, prune_removed=True)
        assert res2.skipped == 60
        assert res2.downloaded == 0

        # Changing cover URL for one album triggers update
        outcome = download_cover(
            settings=settings,
            album_id="alb_0",
            cover_url="https://example.com/cover_0_v2.jpg",
            album_name="Album 0",
            artist_name="Artist",
        )
        assert outcome == "updated"
