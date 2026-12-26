"""API integration tests including >50 album Spotify pagination and Studio PNG endpoints."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.context import SESSION_COOKIE_NAME
from app.main import create_app
from app.schemas import UserProfile
from app.services.spotify_service import SessionData


def _jpg_bytes(rgb: tuple[int, int, int] = (80, 140, 210)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (180, 180), rgb).save(buf, format="JPEG")
    return buf.getvalue()


def _test_settings(tmp_path: Path) -> Settings:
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
        serve_frontend=False,
    )


def test_local_gallery_and_studio_endpoints(tmp_path: Path):
    settings = _test_settings(tmp_path)
    settings.downloads_dir.mkdir(parents=True)
    (settings.downloads_dir / "IGOR - Tyler, The Creator.jpg").write_bytes(_jpg_bytes((240, 150, 180)))
    (settings.downloads_dir / "Blonde - Frank Ocean.jpg").write_bytes(_jpg_bytes((230, 230, 225)))

    app = create_app(settings=settings)
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}

        status_resp = client.get("/api/auth/status")
        assert status_resp.headers.get("x-content-type-options") == "nosniff"
        status = status_resp.json()
        assert status["authenticated"] is False
        assert status["local_album_count"] == 2

        listing = client.get("/api/albums?source=local").json()
        assert listing["source"] == "local"
        assert listing["count"] == 2
        first_id = listing["items"][0]["id"]

        cover_resp = client.get(f"/api/albums/{first_id}/cover")
        assert cover_resp.status_code == 200
        assert cover_resp.headers["content-type"].startswith("image/")

        # Collage endpoint was removed
        collage_resp = client.post("/api/studio/collage", json={"source": "local"})
        assert collage_resp.status_code == 404

        poster_resp = client.post(
            "/api/studio/poster",
            json={
                "source": "local",
                "album_id": first_id,
                "theme": "tinted",
                "custom_tracks": ["Track One", "Track Two"],
            },
        )
        assert poster_resp.status_code == 200
        assert poster_resp.headers["content-type"] == "image/png"

        track_card_resp = client.post(
            "/api/studio/track-card",
            json={
                "source": "local",
                "album_id": first_id,
                "format": "square",
                "theme": "glass",
                "track_name": "Track One",
                "lyrics": "Una frase favorita\npara compartir en HD.",
            },
        )
        assert track_card_resp.status_code == 200
        assert track_card_resp.headers["content-type"] == "image/png"
        with Image.open(io.BytesIO(track_card_resp.content)) as tc_img:
            assert tc_img.size == (1080, 1080)

        all_ids = [item["id"] for item in listing["items"]]
        zip_resp = client.post(
            "/api/albums/download-zip",
            json={"source": "local", "album_ids": all_ids},
        )
        assert zip_resp.status_code == 200
        assert zip_resp.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(zip_resp.content), "r") as zf:
            assert len(zf.namelist()) == 2

        empty_zip_resp = client.post(
            "/api/albums/download-zip",
            json={"source": "local", "album_ids": ["nonexistent"]},
        )
        assert empty_zip_resp.status_code == 400

        # Disk auto-sync endpoint was removed
        removed_sync = client.post("/api/albums/sync")
        assert removed_sync.status_code in (404, 405)


def test_studio_lyrics_endpoint(tmp_path: Path, monkeypatch):
    app = create_app(settings=_test_settings(tmp_path))

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "trackName": "Track One",
        "artistName": "Frank Ocean",
        "albumName": "Blonde",
        "duration": 200,
        "instrumental": False,
        "syncedLyrics": "[00:18.20]Verso uno\n[00:25.80]Verso dos",
        "plainLyrics": "Verso uno\nVerso dos",
    }
    mock_resp.raise_for_status.return_value = None
    monkeypatch.setattr(app.state.ctx.http_client, "get", lambda *args, **kwargs: mock_resp)

    with TestClient(app) as client:
        res = client.get("/api/studio/lyrics?track_name=Track+One&artist_name=Frank+Ocean")
        assert res.status_code == 200
        data = res.json()
        assert data["found"] is True
        assert data["synced"] is True
        assert len(data["lines"]) == 2
        assert data["lines"][0]["timestamp_label"] == "0:18"


def test_spotify_pagination_loads_more_than_50_albums(tmp_path: Path, monkeypatch):
    settings = _test_settings(tmp_path)
    app = create_app(settings=settings)
    ctx = app.state.ctx

    def make_page(start: int, count: int, has_next: bool):
        return {
            "items": [
                {
                    "album": {
                        "id": f"sp_{i}",
                        "name": f"Spotify Album {i}",
                        "artists": [{"name": f"Artist {i % 5}"}],
                        "images": [{"url": f"https://i.scdn.co/image/{i}"}],
                        "release_date": "2024-01-01",
                        "total_tracks": 10,
                        "external_urls": {"spotify": f"https://open.spotify.com/album/sp_{i}"},
                    }
                }
                for i in range(start, start + count)
            ],
            "next": "https://api.spotify.com/v1/me/albums?offset=50&limit=50" if has_next else None,
        }

    mock_sp = MagicMock()
    mock_sp.current_user_saved_albums.side_effect = [
        make_page(0, 50, True),
        make_page(50, 15, False),
    ]

    session = SessionData(
        session_id="test_sid",
        token_info={"access_token": "tok", "expires_at": 9999999999},
        user=UserProfile(id="u1", display_name="Alan"),
    )
    ctx.spotify_store.save_session(session)
    monkeypatch.setattr(ctx.spotify_store, "get_spotify_client", lambda sid: mock_sp)
    monkeypatch.setattr(ctx.spotify_store, "_enrich_album_colors", lambda albums: None)

    with TestClient(app) as client:
        client.cookies.set(SESSION_COOKIE_NAME, "test_sid")

        res = client.get("/api/albums?source=spotify")
        assert res.status_code == 200
        data = res.json()
        assert data["source"] == "spotify"
        assert data["total"] == 65
        assert data["count"] == 65
        assert mock_sp.current_user_saved_albums.call_count == 2
