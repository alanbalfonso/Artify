"""Unit tests for LRCLIB lyrics parsing, lookup fallback, and persistent SQLite caching."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from app.services import lyrics_service
from app.services.lyrics_service import LyricsCache, fetch_lyrics_from_lrclib, parse_synced_lyrics


def _mock_response(status_code: int, payload=None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    return resp


def test_parse_synced_lyrics_strips_metadata_and_sorts():
    raw_lrc = "\n".join(
        [
            "[ar:Bad Bunny]",
            "[ti:Test Track]",
            "[offset:0]",
            "[01:28.05] Segundo verso importante",
            "[00:12.40] Primer verso de prueba",
            "[00:45.00]   ",
            "[00:50.10] ♪",
        ]
    )
    lines = parse_synced_lyrics(raw_lrc)
    assert len(lines) == 2
    assert lines[0].index == 0
    assert lines[0].text == "Primer verso de prueba"
    assert lines[0].timestamp_label == "0:12"
    assert lines[0].timestamp_ms == 12400
    assert lines[1].index == 1
    assert lines[1].text == "Segundo verso importante"
    assert lines[1].timestamp_label == "1:28"
    assert lines[1].timestamp_ms == 88050


def test_fetch_lyrics_exact_get(monkeypatch):
    def fake_get(url, params=None, headers=None, timeout=None):
        assert url == lyrics_service.LRCLIB_GET_URL
        assert params["track_name"] == "Blonde"
        assert params["artist_name"] == "Frank Ocean"
        assert params["duration"] == 210
        assert "User-Agent" in headers
        return _mock_response(
            200,
            {
                "trackName": "Blonde",
                "artistName": "Frank Ocean",
                "albumName": "Blonde",
                "duration": 210,
                "instrumental": False,
                "syncedLyrics": "[00:15.00] First line\n[00:22.50] Second line",
                "plainLyrics": "First line\nSecond line",
            },
        )

    monkeypatch.setattr(lyrics_service.requests, "get", fake_get)
    result = fetch_lyrics_from_lrclib("Blonde", "Frank Ocean", album_name="Blonde", duration_seconds=210)
    assert result.found is True
    assert result.synced is True
    assert len(result.lines) == 2
    assert result.lines[0].timestamp_label == "0:15"


def test_fetch_lyrics_falls_back_to_ranked_search(monkeypatch):
    calls: list[str] = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(url)
        if url == lyrics_service.LRCLIB_GET_URL:
            return _mock_response(404, {})
        assert url == lyrics_service.LRCLIB_SEARCH_URL
        return _mock_response(
            200,
            [
                {
                    "trackName": "Track One (Cover)",
                    "artistName": "Other Artist",
                    "duration": 300,
                    "plainLyrics": "Wrong song",
                },
                {
                    "trackName": "Track One",
                    "artistName": "Frank Ocean",
                    "duration": 182,
                    "syncedLyrics": "[00:40.00] Exact matched line",
                },
            ],
        )

    monkeypatch.setattr(lyrics_service.requests, "get", fake_get)
    result = fetch_lyrics_from_lrclib("Track One", "Frank Ocean", duration_seconds=180)
    assert len(calls) == 2
    assert result.found is True
    assert result.synced is True
    assert result.lines[0].text == "Exact matched line"


def test_lyrics_cache_persists_hits_and_avoids_refetch(tmp_path: Path, monkeypatch):
    call_count = 0

    def fake_fetch(track_name, artist_name, album_name=None, duration_seconds=None):
        nonlocal call_count
        call_count += 1
        return lyrics_service.LyricsLookupResponse(
            found=True,
            synced=True,
            track_name=track_name,
            artist_name=artist_name,
            album_name=album_name,
            duration_seconds=duration_seconds,
            lines=[
                lyrics_service.LyricLine(
                    index=0, text="Cached lyric", timestamp_ms=10000, timestamp_label="0:10"
                )
            ],
        )

    monkeypatch.setattr(lyrics_service, "fetch_lyrics_from_lrclib", fake_fetch)

    db_file = tmp_path / "artify.db"
    cache = LyricsCache(db_file)
    try:
        first = cache.get_or_fetch("Nights", "Frank Ocean", duration_seconds=307)
        second = cache.get_or_fetch("Nights", "Frank Ocean", duration_seconds=307)
    finally:
        cache.close()

    assert call_count == 1
    assert first.found is True
    assert second.lines[0].text == "Cached lyric"
    assert db_file.exists()

    reloaded = LyricsCache(db_file)
    try:
        third = reloaded.get_or_fetch("nights", "frank ocean", duration_seconds=307)
    finally:
        reloaded.close()

    assert call_count == 1
    assert third.lines[0].timestamp_label == "0:10"
