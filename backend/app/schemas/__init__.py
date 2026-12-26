"""Public Pydantic schema exports for Artify API."""

from app.schemas.albums import (
    AlbumItem,
    AlbumsResponse,
    ColorFamily,
    ColorInfo,
    DownloadZipRequest,
    TrackItem,
)
from app.schemas.auth import AuthStatus, UserProfile
from app.schemas.studio import (
    LyricLine,
    LyricsLookupResponse,
    PosterRequest,
    PosterTheme,
    TrackCardFormat,
    TrackCardRequest,
    TrackCardTheme,
)

__all__ = [
    "AlbumItem",
    "AlbumsResponse",
    "AuthStatus",
    "ColorFamily",
    "ColorInfo",
    "DownloadZipRequest",
    "LyricLine",
    "LyricsLookupResponse",
    "PosterRequest",
    "PosterTheme",
    "TrackCardFormat",
    "TrackCardRequest",
    "TrackCardTheme",
    "TrackItem",
    "UserProfile",
]
