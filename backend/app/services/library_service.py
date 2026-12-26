"""Local library scanning, metadata reading, filename sanitization, and ZIP packaging."""

from __future__ import annotations

import hashlib
import io
import json
import os
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.config import Settings
from app.schemas import AlbumItem, ColorInfo
from app.services.color_service import ColorCache, extract_colors_from_bytes

INVALID_FILENAME_CHARS = ["/", "\\", ":", "*", "?", '"', "<", ">", "|"]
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
        with open(metadata_file, encoding="utf-8") as fh:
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


def count_local_albums(settings: Settings) -> int:
    """Count supported cover files in downloads/ without reading metadata or colors."""
    if not settings.downloads_dir.exists():
        return 0
    return sum(
        1
        for entry in settings.downloads_dir.iterdir()
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS
    )


def find_local_file_by_id(settings: Settings, album_id: str) -> Path | None:
    """Resolve a local_<hash> ID back to its file path in downloads/."""
    if not settings.downloads_dir.exists():
        return None
    for entry in sorted(settings.downloads_dir.iterdir()):
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS:
            if make_local_album_id(entry.name) == album_id:
                return entry
    return None


def scan_local_albums(settings: Settings, color_cache: ColorCache | None = None) -> list[AlbumItem]:
    """Scan downloads/ and combine with image_metadata.json to produce AlbumItems."""
    if not settings.downloads_dir.exists():
        return []

    metadata = load_metadata(settings.metadata_file)
    owns_cache = color_cache is None
    cache = color_cache if color_cache is not None else ColorCache(settings.effective_db_path)

    entries = [
        entry
        for entry in settings.downloads_dir.iterdir()
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTS
    ]
    entries.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    pending_colors: dict[str, ColorInfo] = {}
    albums: list[AlbumItem] = []

    try:
        for entry in entries:
            meta = metadata.get(entry.name, {})
            original_name = meta.get("original_name", entry.name)
            parsed_album, parsed_artist = parse_album_and_artist(original_name)

            album_name = meta.get("album_name") or parsed_album
            artist_name = meta.get("artist_name") or parsed_artist
            album_id = make_local_album_id(entry.name)

            colors: ColorInfo | None = None
            try:
                cache_key = f"local:{entry.name}:{entry.stat().st_size}"
                colors = cache.get(cache_key)
                if colors is None:
                    colors = extract_colors_from_bytes(entry.read_bytes())
                    pending_colors[cache_key] = colors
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

        if pending_colors:
            cache.set_many(pending_colors)
    finally:
        if owns_cache:
            cache.close()

    return albums


def _unique_zip_filename(base_filename: str, used_names: set[str]) -> str:
    """Return a unique filename within the ZIP archive."""
    if base_filename not in used_names:
        used_names.add(base_filename)
        return base_filename

    stem, ext = os.path.splitext(base_filename)
    counter = 2
    while True:
        candidate = f"{stem} ({counter}){ext}"
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate
        counter += 1


def build_covers_zip(
    albums: list[AlbumItem],
    image_loader: Callable[[AlbumItem], bytes],
) -> bytes:
    """Fetch selected album covers and package them into an in-memory ZIP archive."""
    if not albums:
        raise ValueError("No se seleccionaron álbumes para descargar.")

    def _fetch(alb: AlbumItem) -> tuple[AlbumItem, bytes | None]:
        try:
            return alb, image_loader(alb)
        except Exception:
            return alb, None

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_fetch, albums))

    buf = io.BytesIO()
    used_names: set[str] = set()
    added_count = 0

    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_STORED) as zf:
        for alb, cover_bytes in results:
            if not cover_bytes:
                continue
            ext = Path(alb.local_filename).suffix.lower() if alb.local_filename else ".jpg"
            if ext not in SUPPORTED_IMAGE_EXTS:
                ext = ".jpg"
            raw_name = sanitize_filename(f"{alb.name} - {alb.artist}{ext}")
            entry_name = _unique_zip_filename(raw_name, used_names)
            zf.writestr(entry_name, cover_bytes)
            added_count += 1

    if added_count == 0:
        raise ValueError("No se pudo obtener ninguna de las portadas seleccionadas.")

    return buf.getvalue()
