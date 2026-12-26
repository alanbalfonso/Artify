"""Tests for SSRF cover guard, ZIP limit, lightweight auth status, and SPA serving."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.core.exceptions import InvalidRequestError
from app.core.http_client import validate_cover_url
from app.main import create_app
from app.services import color_service


def _img_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (30, 120, 200)).save(buf, format="JPEG")
    return buf.getvalue()


def test_validate_cover_url_blocks_ssrf_targets():
    assert validate_cover_url("https://i.scdn.co/image/abc123") == "https://i.scdn.co/image/abc123"
    assert validate_cover_url("https://mosaic.scdn.co/640/xyz") == "https://mosaic.scdn.co/640/xyz"

    for bad_url in [
        "http://i.scdn.co/image/abc123",
        "http://169.254.169.254/latest/meta-data/",
        "https://evil.example.com/cover.jpg",
        "file:///etc/passwd",
        "",
    ]:
        with pytest.raises(InvalidRequestError):
            validate_cover_url(bad_url)


def test_auth_status_does_not_extract_colors(tmp_path: Path, monkeypatch):
    downloads = tmp_path / "downloads"
    downloads.mkdir(parents=True)
    (downloads / "Album - Artist.jpg").write_bytes(_img_bytes())

    def fail_if_called(_bytes):
        raise AssertionError("extract_colors_from_bytes no debe ejecutarse en /api/auth/status")

    monkeypatch.setattr(color_service, "extract_colors_from_bytes", fail_if_called)

    settings = Settings(
        root_dir=tmp_path,
        downloads_dir=downloads,
        metadata_file=tmp_path / "image_metadata.json",
        data_dir=tmp_path / "data",
        client_id="cid",
        client_secret="csec",
        redirect_uri="http://127.0.0.1:8000/api/auth/callback",
        frontend_url="http://127.0.0.1:5173",
        scope="user-library-read",
        serve_frontend=False,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        data = client.get("/api/auth/status").json()
        assert data["local_album_count"] == 1


def test_download_zip_enforces_max_album_limit(tmp_path: Path):
    settings = Settings(
        root_dir=tmp_path,
        downloads_dir=tmp_path / "downloads",
        metadata_file=tmp_path / "image_metadata.json",
        data_dir=tmp_path / "data",
        client_id="cid",
        client_secret="csec",
        redirect_uri="http://127.0.0.1:8000/api/auth/callback",
        frontend_url="http://127.0.0.1:5173",
        scope="user-library-read",
        max_zip_albums=2,
        serve_frontend=False,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        res = client.post(
            "/api/albums/download-zip",
            json={"source": "local", "album_ids": ["a", "b", "c"]},
        )
        assert res.status_code == 400
        assert "máximo 2" in res.json()["detail"]


def test_spa_serving_and_api_404_isolation(tmp_path: Path):
    dist_dir = tmp_path / "frontend" / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>Artify SPA</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('ok')", encoding="utf-8")

    settings = Settings(
        root_dir=tmp_path,
        downloads_dir=tmp_path / "downloads",
        metadata_file=tmp_path / "image_metadata.json",
        data_dir=tmp_path / "data",
        client_id="",
        client_secret="",
        redirect_uri="https://artify.example.com/api/auth/callback",
        frontend_url="https://artify.example.com",
        scope="user-library-read",
        frontend_dist_dir=dist_dir,
        serve_frontend=True,
    )
    assert settings.effective_cookie_secure is True
    assert settings.effective_cors_origins == ["https://artify.example.com"]

    app = create_app(settings=settings)
    with TestClient(app) as client:
        root_resp = client.get("/")
        assert root_resp.status_code == 200
        assert "Artify SPA" in root_resp.text

        spa_resp = client.get("/studio/poster")
        assert spa_resp.status_code == 200
        assert "Artify SPA" in spa_resp.text

        asset_resp = client.get("/assets/app.js")
        assert asset_resp.status_code == 200
        assert "console.log" in asset_resp.text

        api_missing = client.get("/api/does-not-exist")
        assert api_missing.status_code == 404
        assert "detail" in api_missing.json()
