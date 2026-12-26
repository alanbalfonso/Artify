"""Tests for SQLite Database thread-safety, legacy JSON migration, and session encryption."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app.config import Settings
from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.database import Database
from app.schemas import ColorInfo, UserProfile
from app.services.color_service import ColorCache
from app.services.spotify_service import SessionData, SpotifySessionStore


def test_session_crypto_roundtrip_and_tamper_detection():
    secret = "super-strong-test-secret"
    raw = json.dumps({"access_token": "abc", "refresh_token": "xyz"})
    encrypted = encrypt_secret(raw, secret)
    assert encrypted.startswith("enc:v1:")
    assert "abc" not in encrypted
    assert decrypt_secret(encrypted, secret) == raw
    # Plaintext legacy values remain readable
    assert decrypt_secret(raw, secret) == raw

    with pytest.raises(ValueError):
        decrypt_secret(encrypted, "wrong-secret")


def test_sqlite_concurrent_writes_and_reads(tmp_path: Path):
    db = Database(tmp_path / "artify.db")
    cache = ColorCache(db)
    try:
        def worker(idx: int) -> None:
            info = ColorInfo(
                dominant_hex=f"#{idx % 255:02X}4080",
                palette=["#112233", "#445566"],
                hue=float(idx % 360),
                saturation=0.5,
                luminance=0.4,
                color_family="blue",
            )
            cache.set(f"k:{idx}", info)
            assert cache.get(f"k:{idx}") is not None

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(worker, range(80)))

        assert db.count_rows("color_cache") == 80
    finally:
        db.close()


def test_legacy_json_migration_imports_once(tmp_path: Path):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    (data_dir / "color_cache.json").write_text(
        json.dumps(
            {
                "local:a.jpg:10": {
                    "dominant_hex": "#AA2222",
                    "palette": ["#AA2222"],
                    "hue": 0.0,
                    "saturation": 0.8,
                    "luminance": 0.3,
                    "color_family": "red",
                }
            }
        ),
        encoding="utf-8",
    )
    (data_dir / "lyrics_cache.json").write_text(
        json.dumps(
            {
                "frank::nights::307": {
                    "found": True,
                    "instrumental": False,
                    "synced": True,
                    "track_name": "Nights",
                    "artist_name": "Frank Ocean",
                    "source": "lrclib",
                    "lines": [{"index": 0, "text": "Migrated line", "timestamp_ms": 1000, "timestamp_label": "0:01"}],
                }
            }
        ),
        encoding="utf-8",
    )
    (data_dir / "sessions.json").write_text(
        json.dumps(
            {
                "legacy_sid": {
                    "token_info": {"access_token": "tok_legacy", "refresh_token": "ref_legacy"},
                    "user": {"id": "u1", "display_name": "Alan"},
                }
            }
        ),
        encoding="utf-8",
    )

    db = Database(data_dir / "artify.db")
    try:
        first = db.migrate_legacy_json(data_dir, session_secret="mig-secret")
        second = db.migrate_legacy_json(data_dir, session_secret="mig-secret")
        assert first == {"color_cache": 1, "lyrics_cache": 1, "sessions": 1}
        assert second == {"color_cache": 0, "lyrics_cache": 0, "sessions": 0}

        row = db.get_session_row("legacy_sid")
        assert row is not None
        assert str(row["token_info_blob"]).startswith("enc:v1:")

        settings = Settings(
            root_dir=tmp_path,
            downloads_dir=tmp_path / "downloads",
            metadata_file=tmp_path / "image_metadata.json",
            data_dir=data_dir,
            client_id="cid",
            client_secret="csec",
            redirect_uri="https://artify.example.com/api/auth/callback",
            frontend_url="https://artify.example.com",
            scope="user-library-read",
            session_secret="mig-secret",
        )
        store = SpotifySessionStore(settings, database=db)
        loaded = store.get_session("legacy_sid")
        assert loaded is not None
        assert loaded.user is not None and loaded.user.display_name == "Alan"
        assert loaded.token_info["access_token"] == "tok_legacy"

        # New session persists across fresh store instances
        fresh = SessionData(
            session_id="sid_2",
            token_info={"access_token": "tok_2"},
            user=UserProfile(id="u2", display_name="User 2"),
        )
        store.save_session(fresh)
        store.logout("legacy_sid")
        assert store.get_session("legacy_sid") is None

        reloaded_store = SpotifySessionStore(settings, database=db)
        assert reloaded_store.get_session("sid_2") is not None
    finally:
        db.close()
