"""Spotify OAuth session management and paginated library retrieval."""

from __future__ import annotations

import json
import os
import secrets
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import requests
import spotipy
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyOAuth

from app.config import Settings
from app.models import AlbumItem, TrackItem, UserProfile
from app.services.color_service import ColorCache, extract_colors_from_bytes

CACHE_TTL_SECONDS = 300


@dataclass
class SessionData:
    """In-memory and persisted session record."""

    session_id: str
    token_info: dict[str, Any]
    user: Optional[UserProfile] = None
    cached_albums: list[AlbumItem] = field(default_factory=list)
    cached_at: float = 0.0


class SpotifySessionStore:
    """Manage OAuth states, user sessions, and paginated Spotify API calls."""

    def __init__(self, settings: Settings, color_cache: Optional[ColorCache] = None) -> None:
        self.settings = settings
        self.color_cache = color_cache or ColorCache(settings.data_dir / "color_cache.json")
        self._pending_states: dict[str, float] = {}
        self._sessions: dict[str, SessionData] = {}
        self._sessions_file = settings.data_dir / "sessions.json"
        self._load_sessions()

    def _load_sessions(self) -> None:
        if not self._sessions_file.exists():
            return
        try:
            with open(self._sessions_file, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if not isinstance(raw, dict):
                return
            for sid, item in raw.items():
                user_raw = item.get("user")
                user = UserProfile(**user_raw) if user_raw else None
                self._sessions[sid] = SessionData(
                    session_id=sid,
                    token_info=item.get("token_info", {}),
                    user=user,
                )
        except Exception:
            self._sessions = {}

    def _save_sessions(self) -> None:
        self._sessions_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {}
        for sid, session in self._sessions.items():
            payload[sid] = {
                "token_info": session.token_info,
                "user": session.user.model_dump() if session.user else None,
            }
        tmp_path = self._sessions_file.with_suffix(".tmp")
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        os.replace(tmp_path, self._sessions_file)

    def _build_oauth(self, token_info: Optional[dict[str, Any]] = None) -> SpotifyOAuth:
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

    def create_login_url(self) -> str:
        """Generate a Spotify OAuth authorization URL with CSRF state."""
        if not self.settings.spotify_configured:
            raise ValueError("Spotify CLIENT_ID y CLIENT_SECRET no están configurados en .env")
        state = secrets.token_urlsafe(24)
        now = time.time()
        # Clean stale states older than 15 minutes
        self._pending_states = {
            k: v for k, v in self._pending_states.items() if now - v < 900
        }
        self._pending_states[state] = now
        oauth = self._build_oauth()
        return oauth.get_authorize_url(state=state)

    def complete_login(self, code: str, state: str) -> SessionData:
        """Validate CSRF state, exchange code for token, and create session."""
        if not state or state not in self._pending_states:
            raise ValueError("Estado OAuth inválido o expirado. Intenta iniciar sesión de nuevo.")
        self._pending_states.pop(state, None)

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

        session_id = secrets.token_urlsafe(32)
        session = SessionData(session_id=session_id, token_info=token_info, user=user)
        self._sessions[session_id] = session
        self._save_sessions()
        return session

    def get_session(self, session_id: Optional[str]) -> Optional[SessionData]:
        """Return active session if valid, otherwise None."""
        if not session_id:
            return None
        return self._sessions.get(session_id)

    def logout(self, session_id: Optional[str]) -> None:
        """Remove a session from store."""
        if session_id and session_id in self._sessions:
            self._sessions.pop(session_id, None)
            self._save_sessions()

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
            self._save_sessions()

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
    def _normalize_spotify_album(raw_album: dict[str, Any], include_tracks: bool = False) -> Optional[AlbumItem]:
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
        """Populate ColorInfo for Spotify albums using ColorCache + bounded thread pool."""
        to_fetch: list[AlbumItem] = []
        for album in albums:
            if not album.remote_cover_url:
                continue
            cache_key = f"spotify:{album.id}:{album.remote_cover_url}"
            cached = self.color_cache._load().get(cache_key)
            if cached:
                try:
                    from app.models import ColorInfo

                    album.colors = ColorInfo(**cached)
                    continue
                except Exception:
                    pass
            to_fetch.append(album)

        if not to_fetch:
            return

        def _fetch_one(alb: AlbumItem) -> tuple[AlbumItem, Optional[bytes]]:
            try:
                resp = requests.get(alb.remote_cover_url, timeout=10)
                if resp.status_code == 200:
                    return alb, resp.content
            except Exception:
                pass
            return alb, None

        # Enrich up to 60 uncached covers per pass concurrently so first load stays snappy
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_fetch_one, alb) for alb in to_fetch[:60]]
            for fut in as_completed(futures):
                alb, img_bytes = fut.result()
                if img_bytes:
                    try:
                        info = extract_colors_from_bytes(img_bytes)
                        alb.colors = info
                        cache_key = f"spotify:{alb.id}:{alb.remote_cover_url}"
                        self.color_cache._load()[cache_key] = info.model_dump()
                    except Exception:
                        pass
        self.color_cache.save()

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
