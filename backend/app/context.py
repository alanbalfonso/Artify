"""Application context and shared dependency helpers."""

from __future__ import annotations

from fastapi import Request

from app.config import Settings, get_settings
from app.services.color_service import ColorCache
from app.services.spotify_service import SpotifySessionStore

SESSION_COOKIE_NAME = "artify_session"


class AppContext:
    """Holds singleton-like settings and stores on app.state."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.color_cache = ColorCache(self.settings.data_dir / "color_cache.json")
        self.spotify_store = SpotifySessionStore(self.settings, color_cache=self.color_cache)


def get_context(request: Request) -> AppContext:
    """Retrieve AppContext from FastAPI app.state."""
    return request.app.state.ctx
