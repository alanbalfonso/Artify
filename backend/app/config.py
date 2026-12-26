"""Application configuration loaded from the repository root .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
_LOCAL_HOSTS = ("http://127.0.0.1", "http://localhost")


def _parse_optional_bool(raw: str | None) -> bool | None:
    if raw is None or not raw.strip():
        return None
    value = raw.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    return None


def _parse_csv(raw: str | None) -> tuple[str, ...]:
    if not raw or not raw.strip():
        return ()
    return tuple(item.strip().rstrip("/") for item in raw.split(",") if item.strip())


def _parse_int(raw: str | None, default: int, minimum: int = 1) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Configuration settings for Artify backend."""

    root_dir: Path
    downloads_dir: Path
    metadata_file: Path
    data_dir: Path
    client_id: str
    client_secret: str
    redirect_uri: str
    frontend_url: str
    scope: str
    db_path: Path | None = None
    frontend_dist_dir: Path | None = None
    serve_frontend: bool | None = None
    cors_origins: tuple[str, ...] = ()
    cookie_secure: bool | None = None
    session_ttl_seconds: int = 60 * 60 * 24 * 14
    max_zip_albums: int = 100
    session_secret: str = ""

    @property
    def spotify_configured(self) -> bool:
        """Return True if Spotify client credentials are set."""
        return bool(self.client_id.strip() and self.client_secret.strip())

    @property
    def effective_db_path(self) -> Path:
        """Return the resolved SQLite database file path."""
        return self.db_path or (self.data_dir / "artify.db")

    @property
    def effective_frontend_dist_dir(self) -> Path:
        """Return the resolved frontend production build directory."""
        return self.frontend_dist_dir or (self.root_dir / "frontend" / "dist")

    @property
    def should_serve_frontend(self) -> bool:
        """Return True when FastAPI should serve the compiled SPA from frontend/dist."""
        if self.serve_frontend is not None:
            return self.serve_frontend
        return (self.effective_frontend_dist_dir / "index.html").is_file()

    @property
    def effective_cookie_secure(self) -> bool:
        """Enable Secure cookie flag explicitly or automatically for HTTPS origins."""
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.frontend_url.strip().lower().startswith("https://")

    @property
    def effective_cors_origins(self) -> list[str]:
        """Return deduplicated allowed CORS origins."""
        origins: list[str] = []
        primary = self.frontend_url.strip().rstrip("/")
        if primary:
            origins.append(primary)
        for origin in self.cors_origins:
            cleaned = origin.strip().rstrip("/")
            if cleaned and cleaned not in origins:
                origins.append(cleaned)
        if not self.cors_origins and (not primary or primary.startswith(_LOCAL_HOSTS)):
            for local_origin in ("http://127.0.0.1:5173", "http://localhost:5173"):
                if local_origin not in origins:
                    origins.append(local_origin)
        return origins


def get_settings() -> Settings:
    """Build settings from environment variables and defaults."""
    load_dotenv(ROOT_DIR / ".env")
    root = ROOT_DIR

    raw_db_path = os.getenv("DB_PATH", "").strip()
    raw_dist_dir = os.getenv("FRONTEND_DIST_DIR", "").strip()

    return Settings(
        root_dir=root,
        downloads_dir=root / "downloads",
        metadata_file=root / "image_metadata.json",
        data_dir=root / "backend" / "data",
        client_id=os.getenv("CLIENT_ID", "").strip(),
        client_secret=os.getenv("CLIENT_SECRET", "").strip(),
        redirect_uri=os.getenv(
            "SPOTIFY_WEB_REDIRECT_URI",
            "http://127.0.0.1:8000/api/auth/callback",
        ).strip(),
        frontend_url=os.getenv("FRONTEND_URL", "http://127.0.0.1:5173").strip(),
        scope=os.getenv("SCOPE", "user-library-read").strip() or "user-library-read",
        db_path=Path(raw_db_path) if raw_db_path else None,
        frontend_dist_dir=Path(raw_dist_dir) if raw_dist_dir else None,
        serve_frontend=_parse_optional_bool(os.getenv("SERVE_FRONTEND")),
        cors_origins=_parse_csv(os.getenv("CORS_ORIGINS")),
        cookie_secure=_parse_optional_bool(os.getenv("COOKIE_SECURE")),
        session_ttl_seconds=_parse_int(os.getenv("SESSION_TTL_SECONDS"), 60 * 60 * 24 * 14, minimum=60),
        max_zip_albums=_parse_int(os.getenv("MAX_ZIP_ALBUMS"), 100, minimum=1),
        session_secret=os.getenv("SESSION_SECRET", "").strip(),
    )
