"""Application configuration loaded from the repository root .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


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

    @property
    def spotify_configured(self) -> bool:
        """Return True if Spotify client credentials are set."""
        return bool(self.client_id.strip() and self.client_secret.strip())


def get_settings() -> Settings:
    """Build settings from environment variables and defaults."""
    root = ROOT_DIR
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
    )
