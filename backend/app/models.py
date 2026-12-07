"""Pydantic schemas for Artify API."""

from __future__ import annotations

from typing import Literal, Optional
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
    duration_ms: Optional[int] = None
    artists: list[str] = Field(default_factory=list)


class AlbumItem(BaseModel):
    """Normalized album representation for both local and Spotify sources."""

    id: str
    name: str
    artist: str
    artists: list[str] = Field(default_factory=list)
    release_date: Optional[str] = None
    total_tracks: Optional[int] = None
    cover_url: str
    remote_cover_url: Optional[str] = None
    local_filename: Optional[str] = None
    source: Literal["local", "spotify"]
    spotify_url: Optional[str] = None
    colors: Optional[ColorInfo] = None
    tracks: list[TrackItem] = Field(default_factory=list)


class UserProfile(BaseModel):
    """Spotify user profile summary."""

    id: str
    display_name: str
    avatar_url: Optional[str] = None


class AuthStatus(BaseModel):
    """Current authentication and local library status."""

    authenticated: bool
    spotify_configured: bool
    redirect_uri: str
    user: Optional[UserProfile] = None
    local_album_count: int = 0


class SyncRequest(BaseModel):
    """Request options for syncing Spotify saved albums to local downloads."""

    prune_removed: bool = False


class SyncResult(BaseModel):
    """Summary returned after syncing Spotify library to local disk."""

    downloaded: int
    updated: int
    skipped: int
    removed: int
    total_spotify_albums: int


CollagePreset = Literal[
    "grid_3x3",
    "grid_4x4",
    "grid_5x5",
    "wallpaper_16_9",
    "wallpaper_9_16",
]

CollageOrder = Literal["default", "color", "brightness", "random"]


class CollageRequest(BaseModel):
    """Parameters for generating a PNG collage or wallpaper."""

    source: Literal["auto", "local", "spotify"] = "auto"
    preset: CollagePreset = "grid_3x3"
    order: CollageOrder = "color"
    gap: int = Field(default=12, ge=0, le=32)
    background_color: str = Field(default="#0B0B0F", pattern=r"^#[0-9A-Fa-f]{6}$")
    show_labels: bool = False
    album_ids: Optional[list[str]] = None


PosterTheme = Literal["paper", "dark", "tinted"]


class PosterRequest(BaseModel):
    """Parameters for generating a high-resolution vinyl-style album poster."""

    source: Literal["auto", "local", "spotify"] = "auto"
    album_id: str
    theme: PosterTheme = "paper"
    custom_title: Optional[str] = None
    custom_artist: Optional[str] = None
    custom_year: Optional[str] = None
    custom_tracks: Optional[list[str]] = None
    show_palette_hex: bool = True
