"""Pooled HTTP client and cover URL validation (SSRF guard)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter

from app.core.exceptions import InvalidRequestError

ALLOWED_COVER_HOSTS = frozenset(
    {
        "i.scdn.co",
        "mosaic.scdn.co",
        "lineup-images.scdn.co",
        "image-cdn-ak.spotifycdn.com",
        "image-cdn-fa.spotifycdn.com",
    }
)
_ALLOWED_HOST_SUFFIXES = (".scdn.co", ".spotifycdn.com")


def validate_cover_url(url: str, allowed_hosts: set[str] | frozenset[str] | None = None) -> str:
    """Validate that a remote cover URL uses HTTPS and an allowed Spotify CDN host."""
    cleaned = (url or "").strip()
    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").lower()

    if parsed.scheme != "https" or not hostname:
        raise InvalidRequestError("URL de portada no permitida (se requiere HTTPS).")

    hosts = allowed_hosts if allowed_hosts is not None else ALLOWED_COVER_HOSTS
    if hostname in hosts or any(hostname.endswith(suffix) for suffix in _ALLOWED_HOST_SUFFIXES):
        return cleaned

    raise InvalidRequestError(f"Host de portada no permitido: {hostname}")


class HttpClient:
    """Reusable requests.Session wrapper with connection pooling."""

    def __init__(self, pool_connections: int = 16, pool_maxsize: int = 32) -> None:
        self._session = requests.Session()
        adapter = HTTPAdapter(pool_connections=pool_connections, pool_maxsize=pool_maxsize)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int | float = 15,
    ) -> requests.Response:
        return self._session.get(url, params=params, headers=headers, timeout=timeout)

    def close(self) -> None:
        self._session.close()
