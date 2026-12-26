"""Studio rendering and lyrics lookup schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

PosterTheme = Literal["paper", "dark", "tinted"]


class PosterRequest(BaseModel):
    """Parameters for generating a high-resolution vinyl-style album poster."""

    source: Literal["auto", "local", "spotify"] = "auto"
    album_id: str
    theme: PosterTheme = "paper"
    custom_title: str | None = None
    custom_artist: str | None = None
    custom_year: str | None = None
    custom_tracks: list[str] | None = None
    show_palette_hex: bool = True


TrackCardFormat = Literal["square", "story"]
TrackCardTheme = Literal["glass", "gradient", "minimal"]


class TrackCardRequest(BaseModel):
    """Parameters for generating a shareable Track / Lyric Card PNG."""

    source: Literal["auto", "local", "spotify"] = "auto"
    album_id: str
    format: TrackCardFormat = "square"
    theme: TrackCardTheme = "glass"
    track_name: str | None = None
    artist_name: str | None = None
    album_name: str | None = None
    lyrics: str | None = Field(default=None, max_length=320)
    timestamp_current: str | None = Field(default=None, max_length=12)
    duration_label: str | None = Field(default=None, max_length=12)
    show_waveform: bool = True
    show_palette: bool = True


class LyricLine(BaseModel):
    """Single lyric verse with optional synchronized timestamp."""

    index: int
    text: str
    timestamp_ms: int | None = None
    timestamp_label: str | None = None


class LyricsLookupResponse(BaseModel):
    """Normalized lyrics lookup response returned from LRCLIB or SQLite cache."""

    found: bool
    instrumental: bool = False
    synced: bool = False
    track_name: str = ""
    artist_name: str = ""
    album_name: str | None = None
    duration_seconds: int | None = None
    source: str = "lrclib"
    lines: list[LyricLine] = Field(default_factory=list)
