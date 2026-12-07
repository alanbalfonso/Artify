"""Local library scanning, metadata persistence, and safe file downloads."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Iterable, Optional

import requests

from app.config import Settings
from app.models import AlbumItem, SyncResult
from app.services.color_service import ColorCache

INVALID_FILENAME_CHARS = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}
SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def sanitize_filename(name: str) -> str:
    """Sanitize a filename safely for Windows and POSIX filesystems."""
    cleaned = name.strip()
    for char in INVALID_FILENAME_CHARS:
        cleaned = cleaned.replace(char, "-")

    cleaned = cleaned.rstrip(" .")
    if not cleaned:
        return "untitled"

    stem, ext = os.path.splitext(cleaned)
    stem_stripped = stem.rstrip(" .") or "untitled"
    if stem_stripped.upper() in WINDOWS_RESERVED_NAMES:
        stem_stripped = f"_{stem_stripped}"

    return f"{stem_stripped}{ext}"


def make_local_album_id(filename: str) -> str:
    """Create a stable URL-safe album ID from a local filename."""
    digest = hashlib.sha1(filename.encode("utf-8")).hexdigest()[:12]
    return f"local_{digest}"


def parse_album_and_artist(original_filename: str) -> tuple[str, str]:
    """Split '<Album> - <Artist>.ext' using the last ' - ' separator."""
    stem, _ = os.path.splitext(original_filename)
    if " - " in stem:
        album_name, artist_name = stem.rsplit(" - ", 1)
        return album_name.strip() or stem, artist_name.strip() or "Artista desconocido"
    return stem.strip() or "Sin título", "Artista desconocido"


def load_metadata(metadata_file: Path) -> dict[str, dict]:
    """Load image_metadata.json safely using UTF-8."""
    if not metadata_file.exists():
        return {}
    try:
        with open(metadata_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_metadata(metadata_file: Path, metadata: dict[str, dict]) -> None:
    """Atomically write image_metadata.json in UTF-8 without escaping Unicode."""
    metadata_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = metadata_file.with_suffix(".json.tmp")
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=4, ensure_ascii=False)
    os.replace(tmp_path, metadata_file)


def find_local_file_by_id(settings: Settings, album_id: str) -> Optional[Path]:
    """Resolve a local_<hash> ID back to its file path in downloads/."""
    if not settings.downloads_dir.exists():
        return None
    for entry in sorted(settings.downloads_dir.iterdir()):
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS:
            if make_local_album_id(entry.name) == album_id:
                return entry
    return None


def scan_local_albums(settings: Settings, color_cache: Optional[ColorCache] = None) -> list[AlbumItem]:
    """Scan downloads/ and combine with image_metadata.json to produce AlbumItems."""
    if not settings.downloads_dir.exists():
        return []

    metadata = load_metadata(settings.metadata_file)
    cache = color_cache or ColorCache(settings.data_dir / "color_cache.json")

    entries = [
        entry
        for entry in settings.downloads_dir.iterdir()
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS
    ]
    # Sort newest modified first to feel like recently added albums
    entries.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    albums: list[AlbumItem] = []
    for entry in entries:
        meta = metadata.get(entry.name, {})
        original_name = meta.get("original_name", entry.name)
        parsed_album, parsed_artist = parse_album_and_artist(original_name)

        album_name = meta.get("album_name") or parsed_album
        artist_name = meta.get("artist_name") or parsed_artist
        album_id = make_local_album_id(entry.name)

        colors = None
        try:
            cache_key = f"local:{entry.name}:{entry.stat().st_size}"
            colors = cache.get_or_compute(cache_key, entry.read_bytes)
        except Exception:
            colors = None

        albums.append(
            AlbumItem(
                id=album_id,
                name=album_name,
                artist=artist_name,
                artists=[artist_name],
                release_date=meta.get("release_date"),
                total_tracks=meta.get("total_tracks"),
                cover_url=f"/api/albums/{album_id}/cover",
                remote_cover_url=meta.get("cover_url"),
                local_filename=entry.name,
                source="local",
                spotify_url=meta.get("spotify_url"),
                colors=colors,
            )
        )

    return albums


def download_cover(
    settings: Settings,
    album_id: str,
    cover_url: str,
    album_name: str,
    artist_name: str,
    release_date: Optional[str] = None,
    total_tracks: Optional[int] = None,
    spotify_url: Optional[str] = None,
    timeout: int = 15,
) -> str:
    """
    Download or update an album cover in downloads/ and record metadata.

    Returns one of: 'downloaded', 'updated', 'skipped'.
    """
    if not cover_url:
        return "skipped"

    settings.downloads_dir.mkdir(parents=True, exist_ok=True)
    original_name = f"{album_name} - {artist_name}.jpg"
    clean_name = sanitize_filename(original_name)
    target_path = settings.downloads_dir / clean_name

    metadata = load_metadata(settings.metadata_file)
    existing_meta = metadata.get(clean_name, {})

    if target_path.exists():
        recorded_url = existing_meta.get("cover_url")
        # If no cover URL was stored yet (legacy metadata) or URL matches, avoid redundant re-download
        if recorded_url is None or recorded_url == cover_url:
            if not recorded_url:
                metadata[clean_name] = {
                    **existing_meta,
                    "original_name": original_name,
                    "album_id": album_id,
                    "album_name": album_name,
                    "artist_name": artist_name,
                    "cover_url": cover_url,
                    "release_date": release_date,
                    "total_tracks": total_tracks,
                    "spotify_url": spotify_url,
                }
                save_metadata(settings.metadata_file, metadata)
            return "skipped"
        action = "updated"
    else:
        action = "downloaded"

    response = requests.get(cover_url, timeout=timeout)
    response.raise_for_status()

    tmp_img = target_path.with_suffix(".jpg.tmp")
    with open(tmp_img, "wb") as fh:
        fh.write(response.content)
    os.replace(tmp_img, target_path)

    metadata[clean_name] = {
        "original_name": original_name,
        "album_id": album_id,
        "album_name": album_name,
        "artist_name": artist_name,
        "cover_url": cover_url,
        "release_date": release_date,
        "total_tracks": total_tracks,
        "spotify_url": spotify_url,
    }
    save_metadata(settings.metadata_file, metadata)
    return action


def sync_albums_to_disk(
    settings: Settings,
    spotify_albums: Iterable[AlbumItem],
    prune_removed: bool = False,
) -> SyncResult:
    """
    Sync a full paginated list of Spotify albums to downloads/.

    Only deletes local files when prune_removed=True AND the caller passes the
    complete Spotify library, avoiding accidental deletion bugs.
    """
    albums_list = list(spotify_albums)
    downloaded = 0
    updated = 0
    skipped = 0
    removed = 0

    expected_filenames: set[str] = set()
    for album in albums_list:
        original_name = f"{album.name} - {album.artist}.jpg"
        clean_name = sanitize_filename(original_name)
        expected_filenames.add(clean_name)

        url = album.remote_cover_url or album.cover_url
        try:
            outcome = download_cover(
                settings=settings,
                album_id=album.id,
                cover_url=url,
                album_name=album.name,
                artist_name=album.artist,
                release_date=album.release_date,
                total_tracks=album.total_tracks,
                spotify_url=album.spotify_url,
            )
            if outcome == "downloaded":
                downloaded += 1
            elif outcome == "updated":
                updated += 1
            else:
                skipped += 1
        except Exception:
            skipped += 1

    if prune_removed and settings.downloads_dir.exists():
        metadata = load_metadata(settings.metadata_file)
        changed = False
        for entry in list(settings.downloads_dir.iterdir()):
            if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS:
                if entry.name not in expected_filenames:
                    entry.unlink(missing_ok=True)
                    if entry.name in metadata:
                        del metadata[entry.name]
                        changed = True
                    removed += 1
        if changed:
            save_metadata(settings.metadata_file, metadata)

    return SyncResult(
        downloaded=downloaded,
        updated=updated,
        skipped=skipped,
        removed=removed,
        total_spotify_albums=len(albums_list),
    )
