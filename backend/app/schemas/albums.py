"""Album, color, and download schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ColorFamily = Literal[
    "red",
    "orange",
    "yellow",
    "green",
    "cyan",
    "blue",
    "purple",
    "pink",
    "neutral",
]


class ColorInfo(BaseModel):
    """Extracted dominant color, palette, and HSV metrics for an album cover."""

    dominant_hex: str = "#1F2937"
    palette: list[str] = Field(default_factory=list)
    hue: float = 0.0
    saturation: float = 0.0
    luminance: float = 0.15
    color_family: ColorFamily = "neutral"


class TrackItem(BaseModel):
    """Single track entry for an album."""

    number: int
    name: str
    duration_ms: int | None = None
    artists: list[str] = Field(default_factory=list)


class AlbumItem(BaseModel):
    """Normalized album representation for both local and Spotify sources."""

    id: str
    name: str
    artist: str
    artists: list[str] = Field(default_factory=list)
    release_date: str | None = None
    total_tracks: int | None = None
    cover_url: str
    remote_cover_url: str | None = None
    local_filename: str | None = None
    source: Literal["local", "spotify"]
    spotify_url: str | None = None
    colors: ColorInfo | None = None
    tracks: list[TrackItem] = Field(default_factory=list)


class AlbumsResponse(BaseModel):
    """Paginated/filtered gallery response."""

    source: Literal["local", "spotify"]
    total: int
    count: int
    artists: list[str] = Field(default_factory=list)
    items: list[AlbumItem] = Field(default_factory=list)


class DownloadZipRequest(BaseModel):
    """Request parameters for downloading selected album covers as a ZIP archive."""

    source: Literal["auto", "local", "spotify"] = "auto"
    album_ids: list[str] = Field(..., min_length=1, max_length=100)
