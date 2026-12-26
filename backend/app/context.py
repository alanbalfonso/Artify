"""Application context and shared dependency helpers."""

from __future__ import annotations

from fastapi import Request

from app.config import Settings, get_settings
from app.core.database import Database
from app.core.http_client import HttpClient
from app.services.catalog_service import CatalogService
from app.services.color_service import ColorCache
from app.services.lyrics_service import LyricsCache
from app.services.spotify_service import SpotifySessionStore

SESSION_COOKIE_NAME = "artify_session"


class AppContext:
    """Holds shared settings, SQLite database, pooled HTTP client, and services on app.state."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.database = Database(self.settings.effective_db_path)
        self.database.migrate_legacy_json(
            self.settings.data_dir,
            session_secret=self.settings.session_secret,
            default_session_ttl=self.settings.session_ttl_seconds,
        )
        self.http_client = HttpClient()
        self.color_cache = ColorCache(self.database)
        self.lyrics_cache = LyricsCache(self.database, http_client=self.http_client)
        self.spotify_store = SpotifySessionStore(
            self.settings,
            database=self.database,
            color_cache=self.color_cache,
            http_client=self.http_client,
        )
        self.catalog_service = CatalogService(
            settings=self.settings,
            spotify_store=self.spotify_store,
            color_cache=self.color_cache,
            http_client=self.http_client,
        )

    def close(self) -> None:
        """Release pooled HTTP connections and close the SQLite database."""
        self.http_client.close()
        self.database.close()


def get_context(request: Request) -> AppContext:
    """Retrieve AppContext from FastAPI app.state."""
    return request.app.state.ctx
