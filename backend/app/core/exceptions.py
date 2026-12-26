"""Typed domain exceptions for Artify backend."""

from __future__ import annotations


class ArtifyError(Exception):
    """Base error mapped directly to an HTTP response by FastAPI."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class InvalidRequestError(ArtifyError):
    """Raised when client input fails domain validation."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=400)


class AuthRequiredError(ArtifyError):
    """Raised when an operation requires a valid Spotify session."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=401)


class ResourceNotFoundError(ArtifyError):
    """Raised when a requested album, track, or file does not exist."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404)


class UpstreamServiceError(ArtifyError):
    """Raised when an upstream service (Spotify CDN/API or LRCLIB) fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=502)
