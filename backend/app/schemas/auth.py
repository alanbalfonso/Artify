"""Authentication and user profile schemas."""

from __future__ import annotations

from pydantic import BaseModel


class UserProfile(BaseModel):
    """Spotify user profile summary."""

    id: str
    display_name: str
    avatar_url: str | None = None


class AuthStatus(BaseModel):
    """Current authentication and local library status."""

    authenticated: bool
    spotify_configured: bool
    redirect_uri: str
    user: UserProfile | None = None
    local_album_count: int = 0
