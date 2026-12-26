"""Lyrics lookup via LRCLIB with synced LRC parsing and SQLite caching."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests

from app.core.database import Database
from app.core.http_client import HttpClient
from app.schemas import LyricLine, LyricsLookupResponse

LRCLIB_USER_AGENT = "ArtifyStudio/2.0 (https://github.com/artify-studio)"
LRCLIB_GET_URL = "https://lrclib.net/api/get"
LRCLIB_SEARCH_URL = "https://lrclib.net/api/search"

_LRC_TIMESTAMP_RE = re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]")
_EDITION_SUFFIX_RE = re.compile(
    r"\s*[\(\[](?:remaster(?:ed)?|deluxe|bonus|live|acoustic|radio edit|explicit|clean|version|edition|feat\.?|ft\.?|mono|stereo|anniversary|expanded)[^\)\]]*[\)\]]",
    re.IGNORECASE,
)
_DASH_EDITION_RE = re.compile(
    r"\s*[-–]\s*(?:remaster(?:ed)?|live|acoustic|radio edit|mono|stereo|deluxe|single version|album version).*$",
    re.IGNORECASE,
)


def clean_track_query(title: str) -> str:
    """Strip common edition/remaster/featuring suffixes to improve fallback searches."""
    cleaned = _EDITION_SUFFIX_RE.sub("", title)
    cleaned = _DASH_EDITION_RE.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or title.strip()


def parse_synced_lyrics(raw_lrc: str) -> list[LyricLine]:
    """Parse LRC-formatted synchronized lyrics into sorted LyricLine entries."""
    parsed: list[tuple[int, str, str]] = []

    for raw_line in raw_lrc.splitlines():
        matches = list(_LRC_TIMESTAMP_RE.finditer(raw_line))
        if not matches:
            continue

        text = _LRC_TIMESTAMP_RE.sub("", raw_line).strip()
        if not text or text == "♪":
            continue

        for match in matches:
            mins = int(match.group(1))
            secs = int(match.group(2))
            frac = match.group(3)
            millis = int(frac.ljust(3, "0")[:3]) if frac else 0
            timestamp_ms = (mins * 60 + secs) * 1000 + millis
            timestamp_label = f"{mins}:{secs:02d}"
            parsed.append((timestamp_ms, timestamp_label, text))

    parsed.sort(key=lambda item: item[0])
    return [
        LyricLine(
            index=idx,
            text=text,
            timestamp_ms=ts_ms,
            timestamp_label=ts_label,
        )
        for idx, (ts_ms, ts_label, text) in enumerate(parsed)
    ]


def parse_plain_lyrics(raw_plain: str) -> list[LyricLine]:
    """Split plain-text lyrics into non-empty indexed LyricLine entries."""
    lines: list[LyricLine] = []
    for raw_line in raw_plain.splitlines():
        text = raw_line.strip()
        if not text:
            continue
        lines.append(LyricLine(index=len(lines), text=text))
    return lines


def _response_from_lrclib_item(
    item: dict[str, Any],
    fallback_track: str,
    fallback_artist: str,
    fallback_album: str | None,
    fallback_duration: int | None,
) -> LyricsLookupResponse:
    instrumental = bool(item.get("instrumental"))
    raw_synced = item.get("syncedLyrics") or ""
    raw_plain = item.get("plainLyrics") or ""

    synced_lines = parse_synced_lyrics(raw_synced) if raw_synced else []
    if synced_lines:
        lines = synced_lines
        is_synced = True
    else:
        lines = parse_plain_lyrics(raw_plain) if raw_plain else []
        is_synced = False

    duration_val = item.get("duration")
    try:
        duration_sec = int(round(float(duration_val))) if duration_val is not None else fallback_duration
    except (TypeError, ValueError):
        duration_sec = fallback_duration

    has_content = instrumental or bool(lines)
    return LyricsLookupResponse(
        found=has_content,
        instrumental=instrumental,
        synced=is_synced,
        track_name=str(item.get("trackName") or fallback_track),
        artist_name=str(item.get("artistName") or fallback_artist),
        album_name=item.get("albumName") or fallback_album,
        duration_seconds=duration_sec,
        source="lrclib",
        lines=lines,
    )


def _rank_search_candidate(
    item: dict[str, Any],
    target_track: str,
    target_artist: str,
    target_duration: int | None,
) -> tuple[int, int, int, int]:
    """Score LRCLIB search candidates (higher tuple is better)."""
    item_artist = str(item.get("artistName") or "").strip().casefold()
    item_track = str(item.get("trackName") or "").strip().casefold()
    t_artist = target_artist.strip().casefold()
    t_track = target_track.strip().casefold()
    t_track_clean = clean_track_query(target_track).casefold()

    artist_score = (
        2 if item_artist == t_artist else (1 if t_artist in item_artist or item_artist in t_artist else 0)
    )
    if item_track == t_track:
        track_score = 3
    elif item_track == t_track_clean or clean_track_query(item_track).casefold() == t_track_clean:
        track_score = 2
    elif t_track_clean and (t_track_clean in item_track or item_track in t_track_clean):
        track_score = 1
    else:
        track_score = 0

    synced_score = 1 if (item.get("syncedLyrics") or "").strip() else 0

    duration_score = 0
    if target_duration is not None and item.get("duration") is not None:
        try:
            diff = abs(float(item["duration"]) - float(target_duration))
            if diff <= 3:
                duration_score = 3
            elif diff <= 10:
                duration_score = 2
            elif diff <= 25:
                duration_score = 1
        except (TypeError, ValueError):
            duration_score = 0

    return (artist_score + track_score, synced_score, duration_score, track_score)


def fetch_lyrics_from_lrclib(
    track_name: str,
    artist_name: str,
    album_name: str | None = None,
    duration_seconds: int | None = None,
    http_client: HttpClient | None = None,
) -> LyricsLookupResponse:
    """Fetch lyrics from LRCLIB via exact /api/get lookup with /api/search fallback."""
    headers = {"User-Agent": LRCLIB_USER_AGENT}
    clean_track = track_name.strip()
    clean_artist = artist_name.strip()
    clean_album = (album_name or "").strip() or None
    getter = http_client.get if http_client is not None else requests.get

    get_params: dict[str, str | int] = {
        "track_name": clean_track,
        "artist_name": clean_artist,
    }
    if clean_album:
        get_params["album_name"] = clean_album
    if duration_seconds is not None and duration_seconds > 0:
        get_params["duration"] = int(duration_seconds)

    get_resp = getter(LRCLIB_GET_URL, params=get_params, headers=headers, timeout=8)
    if get_resp.status_code == 200:
        payload = get_resp.json()
        if isinstance(payload, dict):
            parsed = _response_from_lrclib_item(
                payload,
                fallback_track=clean_track,
                fallback_artist=clean_artist,
                fallback_album=clean_album,
                fallback_duration=duration_seconds,
            )
            if parsed.found:
                return parsed
    elif get_resp.status_code not in (400, 404):
        get_resp.raise_for_status()

    candidates: list[dict[str, Any]] = []
    search_resp = getter(
        LRCLIB_SEARCH_URL,
        params={"track_name": clean_track, "artist_name": clean_artist},
        headers=headers,
        timeout=8,
    )
    if search_resp.status_code == 200:
        data = search_resp.json()
        if isinstance(data, list):
            candidates = [item for item in data if isinstance(item, dict)]

    simplified_track = clean_track_query(clean_track)
    if not candidates and simplified_track.casefold() != clean_track.casefold():
        retry_resp = getter(
            LRCLIB_SEARCH_URL,
            params={"q": f"{simplified_track} {clean_artist}"},
            headers=headers,
            timeout=8,
        )
        if retry_resp.status_code == 200:
            data = retry_resp.json()
            if isinstance(data, list):
                candidates = [item for item in data if isinstance(item, dict)]

    usable = [
        item
        for item in candidates
        if (item.get("syncedLyrics") or "").strip()
        or (item.get("plainLyrics") or "").strip()
        or bool(item.get("instrumental"))
    ]
    if usable:
        best = max(
            usable,
            key=lambda item: _rank_search_candidate(item, clean_track, clean_artist, duration_seconds),
        )
        result = _response_from_lrclib_item(
            best,
            fallback_track=clean_track,
            fallback_artist=clean_artist,
            fallback_album=clean_album,
            fallback_duration=duration_seconds,
        )
        if result.found:
            return result

    return LyricsLookupResponse(
        found=False,
        track_name=clean_track,
        artist_name=clean_artist,
        album_name=clean_album,
        duration_seconds=duration_seconds,
    )


class LyricsCache:
    """Thread-safe SQLite-backed cache for successful LRCLIB lyrics lookups."""

    def __init__(self, store: Database | Path, http_client: HttpClient | None = None) -> None:
        if isinstance(store, Database):
            self._db = store
            self._owns_db = False
        else:
            self._db = Database(store)
            self._owns_db = True
        self._http_client = http_client

    @staticmethod
    def make_key(track_name: str, artist_name: str, duration_seconds: int | None) -> str:
        return f"{artist_name.strip().casefold()}::{track_name.strip().casefold()}::{duration_seconds or 0}"

    def get_or_fetch(
        self,
        track_name: str,
        artist_name: str,
        album_name: str | None = None,
        duration_seconds: int | None = None,
    ) -> LyricsLookupResponse:
        key = self.make_key(track_name, artist_name, duration_seconds)
        raw = self._db.get_kv("lyrics_cache", key)
        if raw:
            try:
                return LyricsLookupResponse(**json.loads(raw))
            except Exception:
                pass

        if self._http_client is not None:
            result = fetch_lyrics_from_lrclib(
                track_name=track_name,
                artist_name=artist_name,
                album_name=album_name,
                duration_seconds=duration_seconds,
                http_client=self._http_client,
            )
        else:
            result = fetch_lyrics_from_lrclib(
                track_name=track_name,
                artist_name=artist_name,
                album_name=album_name,
                duration_seconds=duration_seconds,
            )
        if result.found:
            self._db.set_kv("lyrics_cache", key, json.dumps(result.model_dump(), ensure_ascii=False))
        return result

    def close(self) -> None:
        if self._owns_db:
            self._db.close()
