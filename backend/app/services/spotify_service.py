"""Spotify OAuth session management (SQLite-backed) and paginated library retrieval."""

from __future__ import annotations

import json
import logging
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any

import spotipy
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyOAuth

from app.config import Settings
from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.database import Database
from app.core.http_client import HttpClient, validate_cover_url
from app.schemas import AlbumItem, ColorInfo, TrackItem, UserProfile
from app.services.color_service import ColorCache, extract_colors_from_bytes

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 300
OAUTH_STATE_TTL_SECONDS = 900


@dataclass
class SessionData:
    """In-memory and SQLite-persisted session record."""

    session_id: str
    token_info: dict[str, Any]
    user: UserProfile | None = None
    cached_albums: list[AlbumItem] = field(default_factory=list)
    cached_at: float = 0.0
    last_accessed_at: float = field(default_factory=time.time)


class SpotifySessionStore:
    """Manage OAuth states, SQLite-backed user sessions, and paginated Spotify API calls."""

    def __init__(
        self,
        settings: Settings,
        database: Database | None = None,
        color_cache: ColorCache | None = None,
        http_client: HttpClient | None = None,
    ) -> None:
        self.settings = settings
        self._owns_db = database is None
        self._db = database if database is not None else Database(settings.effective_db_path)
        self._owns_cache = color_cache is None
        self.color_cache = color_cache if color_cache is not None else ColorCache(self._db)
        self._owns_http = http_client is None
        self.http_client = http_client if http_client is not None else HttpClient()
        self._lock = threading.RLock()
        self._sessions: dict[str, SessionData] = {}
        self._db.purge_expired_sessions()

    def _build_oauth(self, token_info: dict[str, Any] | None = None) -> SpotifyOAuth:
        cache_handler = MemoryCacheHandler(token_info=token_info)
        return SpotifyOAuth(
            client_id=self.settings.client_id,
            client_secret=self.settings.client_secret,
            redirect_uri=self.settings.redirect_uri,
            scope=self.settings.scope,
            open_browser=False,
            show_dialog=False,
            cache_handler=cache_handler,
        )

    def _persist_session(self, session: SessionData) -> None:
        now = time.time()
        session.last_accessed_at = now
        token_json = json.dumps(session.token_info, ensure_ascii=False)
        token_blob = encrypt_secret(token_json, self.settings.session_secret)
        user_json = json.dumps(session.user.model_dump(), ensure_ascii=False) if session.user else None
        expires_at = now + self.settings.session_ttl_seconds
        self._db.upsert_session_row(
            session_id=session.session_id,
            token_info_blob=token_blob,
            user_json=user_json,
            expires_at=expires_at,
            last_accessed_at=now,
        )
        with self._lock:
            self._sessions[session.session_id] = session

    def save_session(self, session: SessionData) -> None:
        """Persist a session record and update the in-memory cache."""
        self._persist_session(session)

    def create_login_url(self) -> str:
        """Generate a Spotify OAuth authorization URL with SQLite-persisted CSRF state."""
        if not self.settings.spotify_configured:
            raise ValueError("Spotify CLIENT_ID y CLIENT_SECRET no están configurados en .env")
        state = secrets.token_urlsafe(24)
        self._db.put_oauth_state(state, max_age_seconds=OAUTH_STATE_TTL_SECONDS)
        oauth = self._build_oauth()
        return oauth.get_authorize_url(state=state)

    def complete_login(self, code: str, state: str) -> SessionData:
        """Validate CSRF state, exchange code for token, and persist session in SQLite."""
        if not self._db.pop_oauth_state(state, max_age_seconds=OAUTH_STATE_TTL_SECONDS):
            raise ValueError("Estado OAuth inválido o expirado. Intenta iniciar sesión de nuevo.")

        oauth = self._build_oauth()
        token_info = oauth.get_access_token(code, as_dict=True, check_cache=False)
        client = spotipy.Spotify(auth=token_info["access_token"])
        profile_raw = client.current_user()
        images = profile_raw.get("images") or []
        avatar_url = images[0].get("url") if images else None
        user = UserProfile(
            id=profile_raw.get("id", "me"),
            display_name=profile_raw.get("display_name") or profile_raw.get("id") or "Usuario Spotify",
            avatar_url=avatar_url,
        )

        self._db.purge_expired_sessions()
        session_id = secrets.token_urlsafe(32)
        session = SessionData(session_id=session_id, token_info=token_info, user=user)
        self._persist_session(session)
        return session

    def get_session(self, session_id: str | None) -> SessionData | None:
        """Return active session from memory or SQLite if valid and unexpired."""
        if not session_id:
            return None

        now = time.time()
        with self._lock:
            cached = self._sessions.get(session_id)
            if cached is not None:
                if (now - cached.last_accessed_at) <= self.settings.session_ttl_seconds:
                    cached.last_accessed_at = now
                    return cached
                self._sessions.pop(session_id, None)

        row = self._db.get_session_row(session_id)
        if not row:
            return None

        if float(row["expires_at"]) < now:
            self._db.delete_session_row(session_id)
            return None

        try:
            token_json = decrypt_secret(str(row["token_info_blob"]), self.settings.session_secret)
            token_info = json.loads(token_json)
            if not isinstance(token_info, dict):
                raise ValueError("token_info inválido")
            user_raw = json.loads(str(row["user_json"])) if row.get("user_json") else None
            user = UserProfile(**user_raw) if isinstance(user_raw, dict) else None
        except Exception as exc:
            logger.warning("Sesión corrupta o clave incompatible (%s); eliminando.", exc)
            self._db.delete_session_row(session_id)
            return None

        session = SessionData(
            session_id=session_id,
            token_info=token_info,
            user=user,
            last_accessed_at=now,
        )
        self._db.touch_session(session_id, now + self.settings.session_ttl_seconds)
        with self._lock:
            self._sessions[session_id] = session
        return session

    def logout(self, session_id: str | None) -> None:
        """Remove a session from both memory and SQLite."""
        if not session_id:
            return
        with self._lock:
            self._sessions.pop(session_id, None)
        self._db.delete_session_row(session_id)

    def get_spotify_client(self, session_id: str) -> spotipy.Spotify:
        """Return an authenticated Spotipy client, refreshing expired tokens."""
        session = self.get_session(session_id)
        if not session:
            raise PermissionError("Sesión de Spotify no encontrada o expirada.")

        oauth = self._build_oauth(token_info=session.token_info)
        if oauth.is_token_expired(session.token_info):
            refresh_token = session.token_info.get("refresh_token")
            if not refresh_token:
                raise PermissionError("El token expiró y no hay refresh_token disponible.")
            new_token = oauth.refresh_access_token(refresh_token)
            session.token_info = new_token
            self._persist_session(session)

        return spotipy.Spotify(auth=session.token_info["access_token"])

    @staticmethod
    def _call_with_retry(fn, *args, **kwargs):
        """Invoke a Spotipy call handling HTTP 429 rate-limit Retry-After."""
        for attempt in range(3):
            try:
                return fn(*args, **kwargs)
            except SpotifyException as exc:
                if exc.http_status == 429 and attempt < 2:
                    retry_after = 2
                    if exc.headers and "Retry-After" in exc.headers:
                        try:
                            retry_after = max(1, min(10, int(exc.headers["Retry-After"])))
                        except ValueError:
                            retry_after = 2
                    time.sleep(retry_after)
                    continue
                raise

    @staticmethod
    def _normalize_spotify_album(raw_album: dict[str, Any], include_tracks: bool = False) -> AlbumItem | None:
        images = raw_album.get("images") or []
        if not images:
            return None
        cover_url = images[0].get("url")
        if not cover_url:
            return None

        artists_list = [a.get("name", "") for a in (raw_album.get("artists") or []) if a.get("name")]
        primary_artist = artists_list[0] if artists_list else "Artista desconocido"

        tracks: list[TrackItem] = []
        if include_tracks:
            track_items = ((raw_album.get("tracks") or {}).get("items")) or []
            for idx, tr in enumerate(track_items, start=1):
                tr_artists = [a.get("name", "") for a in (tr.get("artists") or []) if a.get("name")]
                tracks.append(
                    TrackItem(
                        number=tr.get("track_number") or idx,
                        name=tr.get("name") or f"Track {idx}",
                        duration_ms=tr.get("duration_ms"),
                        artists=tr_artists,
                    )
                )

        album_id = raw_album.get("id") or ""
        return AlbumItem(
            id=album_id,
            name=raw_album.get("name") or "Sin título",
            artist=primary_artist,
            artists=artists_list or [primary_artist],
            release_date=raw_album.get("release_date"),
            total_tracks=raw_album.get("total_tracks"),
            cover_url=f"/api/albums/{album_id}/cover",
            remote_cover_url=cover_url,
            source="spotify",
            spotify_url=(raw_album.get("external_urls") or {}).get("spotify"),
            tracks=tracks,
        )

    def _enrich_album_colors(self, albums: list[AlbumItem]) -> None:
        """Populate ColorInfo for Spotify albums using ColorCache + pooled HTTP requests."""
        to_fetch: list[AlbumItem] = []
        for album in albums:
            if not album.remote_cover_url:
                continue
            cache_key = f"spotify:{album.id}:{album.remote_cover_url}"
            cached = self.color_cache.get(cache_key)
            if cached is not None:
                album.colors = cached
                continue
            to_fetch.append(album)

        if not to_fetch:
            return

        def _fetch_one(alb: AlbumItem) -> tuple[AlbumItem, bytes | None]:
            try:
                safe_url = validate_cover_url(alb.remote_cover_url or "")
                resp = self.http_client.get(safe_url, timeout=10)
                if resp.status_code == 200:
                    return alb, resp.content
            except Exception:
                pass
            return alb, None

        new_colors: dict[str, ColorInfo] = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_fetch_one, alb) for alb in to_fetch[:60]]
            for fut in as_completed(futures):
                alb, img_bytes = fut.result()
                if img_bytes:
                    try:
                        info = extract_colors_from_bytes(img_bytes)
                        alb.colors = info
                        cache_key = f"spotify:{alb.id}:{alb.remote_cover_url}"
                        new_colors[cache_key] = info
                    except Exception:
                        pass

        if new_colors:
            self.color_cache.set_many(new_colors)

    def fetch_all_saved_albums(
        self,
        session_id: str,
        refresh: bool = False,
        enrich_colors: bool = True,
    ) -> list[AlbumItem]:
        """Fetch the user's entire saved album library via complete pagination."""
        session = self.get_session(session_id)
        if not session:
            raise PermissionError("Sesión de Spotify no encontrada o expirada.")

        now = time.time()
        if not refresh and session.cached_albums and (now - session.cached_at < CACHE_TTL_SECONDS):
            return session.cached_albums

        client = self.get_spotify_client(session_id)
        albums: list[AlbumItem] = []
        seen_ids: set[str] = set()
        offset = 0
        limit = 50

        while True:
            page = self._call_with_retry(client.current_user_saved_albums, limit=limit, offset=offset)
            items = page.get("items") or []
            for item in items:
                raw_album = item.get("album")
                if not raw_album:
                    continue
                normalized = self._normalize_spotify_album(raw_album, include_tracks=False)
                if normalized and normalized.id not in seen_ids:
                    seen_ids.add(normalized.id)
                    albums.append(normalized)

            if not page.get("next") or not items:
                break
            offset += limit

        if enrich_colors and albums:
            self._enrich_album_colors(albums)

        session.cached_albums = albums
        session.cached_at = time.time()
        return albums

    def fetch_album_detail(self, session_id: str, album_id: str) -> AlbumItem:
        """Fetch full Spotify album details including tracklist."""
        client = self.get_spotify_client(session_id)
        raw_album = self._call_with_retry(client.album, album_id)
        album = self._normalize_spotify_album(raw_album, include_tracks=True)
        if not album:
            raise ValueError("No se encontró el álbum en Spotify.")
        self._enrich_album_colors([album])
        return album

    def close(self) -> None:
        if self._owns_http:
            self.http_client.close()
        if self._owns_cache:
            self.color_cache.close()
        if self._owns_db:
            self._db.close()
