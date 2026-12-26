"""Catalog service unifying local library and Spotify album operations."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

from app.config import Settings
from app.core.exceptions import (
    ArtifyError,
    AuthRequiredError,
    InvalidRequestError,
    ResourceNotFoundError,
    UpstreamServiceError,
)
from app.core.http_client import HttpClient, validate_cover_url
from app.schemas import AlbumItem, AlbumsResponse
from app.services.color_service import ColorCache, rainbow_sort_key
from app.services.library_service import (
    build_covers_zip,
    find_local_file_by_id,
    sanitize_filename,
    scan_local_albums,
)
from app.services.spotify_service import SpotifySessionStore

logger = logging.getLogger(__name__)

LibrarySource = Literal["auto", "local", "spotify"]
ResolvedSource = Literal["local", "spotify"]
SortMode = Literal["default", "title", "artist", "color", "brightness"]


class CatalogService:
    """Orchestrates album discovery, filtering, cover retrieval, and ZIP exports."""

    def __init__(
        self,
        settings: Settings,
        spotify_store: SpotifySessionStore,
        color_cache: ColorCache,
        http_client: HttpClient,
    ) -> None:
        self.settings = settings
        self.spotify_store = spotify_store
        self.color_cache = color_cache
        self.http_client = http_client

    def resolve_albums(
        self,
        session_id: str | None,
        source: LibrarySource = "auto",
        refresh: bool = False,
    ) -> tuple[list[AlbumItem], ResolvedSource]:
        """Load albums from Spotify (when requested/authenticated) or local downloads/."""
        session = self.spotify_store.get_session(session_id)

        if source == "spotify":
            if not session:
                raise AuthRequiredError("Conecta tu cuenta de Spotify para ver tu biblioteca en línea.")
            try:
                return (
                    self.spotify_store.fetch_all_saved_albums(session.session_id, refresh=refresh),
                    "spotify",
                )
            except PermissionError as exc:
                raise AuthRequiredError(str(exc)) from exc
            except Exception as exc:
                logger.exception("Error al consultar biblioteca de Spotify")
                raise UpstreamServiceError("Error al consultar la biblioteca de Spotify.") from exc

        if source == "auto" and session is not None:
            try:
                return (
                    self.spotify_store.fetch_all_saved_albums(session.session_id, refresh=refresh),
                    "spotify",
                )
            except Exception as exc:
                logger.warning("Fallo temporal en Spotify; usando biblioteca local: %s", exc)

        return scan_local_albums(self.settings, self.color_cache), "local"

    def list_albums(
        self,
        session_id: str | None,
        source: LibrarySource = "auto",
        search: str = "",
        artist: str = "",
        color_family: str = "",
        sort: SortMode = "default",
        refresh: bool = False,
    ) -> AlbumsResponse:
        """Return filtered and sorted albums from the active source."""
        albums, resolved_source = self.resolve_albums(session_id, source=source, refresh=refresh)

        available_artists = sorted({alb.artist for alb in albums if alb.artist}, key=str.casefold)
        filtered = albums

        q = search.strip().casefold()
        if q:
            filtered = [
                alb
                for alb in filtered
                if q in alb.name.casefold() or any(q in ar.casefold() for ar in alb.artists)
            ]

        if artist.strip():
            target_artist = artist.strip().casefold()
            filtered = [alb for alb in filtered if alb.artist.casefold() == target_artist]

        if color_family.strip() and color_family.strip() != "all":
            target_family = color_family.strip().casefold()
            filtered = [
                alb for alb in filtered if alb.colors and alb.colors.color_family.casefold() == target_family
            ]

        if sort == "title":
            filtered = sorted(filtered, key=lambda a: a.name.casefold())
        elif sort == "artist":
            filtered = sorted(filtered, key=lambda a: (a.artist.casefold(), a.name.casefold()))
        elif sort == "color":
            filtered = sorted(filtered, key=lambda a: rainbow_sort_key(a.colors))
        elif sort == "brightness":
            filtered = sorted(filtered, key=lambda a: a.colors.luminance if a.colors else 0.0, reverse=True)

        return AlbumsResponse(
            source=resolved_source,
            total=len(albums),
            count=len(filtered),
            artists=available_artists,
            items=filtered,
        )

    def get_album_detail(
        self,
        album_id: str,
        source: LibrarySource,
        session_id: str | None,
    ) -> AlbumItem:
        """Return detailed metadata (including Spotify tracklist when available)."""
        if album_id.startswith("local_") or source == "local":
            for alb in scan_local_albums(self.settings, self.color_cache):
                if alb.id == album_id:
                    return alb
            raise ResourceNotFoundError("Álbum local no encontrado.")

        session = self.spotify_store.get_session(session_id)
        if not session:
            raise AuthRequiredError("Conecta tu cuenta de Spotify para ver detalles de este álbum.")

        try:
            return self.spotify_store.fetch_album_detail(session.session_id, album_id)
        except PermissionError as exc:
            raise AuthRequiredError(str(exc)) from exc
        except Exception as exc:
            logger.warning("No se pudo obtener detalle de álbum %s: %s", album_id, exc)
            raise ResourceNotFoundError("No se pudo obtener el álbum solicitado.") from exc

    def resolve_album_for_studio(
        self,
        album_id: str,
        source: LibrarySource,
        session_id: str | None,
        *,
        require_tracks: bool = False,
    ) -> AlbumItem:
        """Resolve an album for poster or track-card rendering, hydrating Spotify tracks if needed."""
        albums, resolved_source = self.resolve_albums(session_id, source=source, refresh=False)
        album = next((alb for alb in albums if alb.id == album_id), None)

        if album is None and not album_id.startswith("local_") and session_id:
            try:
                album = self.spotify_store.fetch_album_detail(session_id, album_id)
            except Exception:
                album = None
        elif (
            album is not None
            and require_tracks
            and resolved_source == "spotify"
            and not album.tracks
            and session_id
        ):
            try:
                album = self.spotify_store.fetch_album_detail(session_id, album.id)
            except Exception:
                pass

        if album is None:
            raise ResourceNotFoundError("Álbum no encontrado para generar la imagen.")
        return album

    def _download_remote_cover(self, url: str) -> tuple[bytes, str]:
        safe_url = validate_cover_url(url)
        try:
            resp = self.http_client.get(safe_url, timeout=15)
            resp.raise_for_status()
        except ArtifyError:
            raise
        except Exception as exc:
            logger.warning("Error descargando portada remota: %s", exc)
            raise UpstreamServiceError("Error al descargar la portada desde Spotify.") from exc
        content_type = resp.headers.get("Content-Type", "image/jpeg")
        return resp.content, content_type

    def load_cover_bytes(self, album: AlbumItem, session_id: str | None) -> bytes:
        """Load raw cover bytes for either a local file or a Spotify album."""
        if album.source == "local" or album.id.startswith("local_"):
            path = find_local_file_by_id(self.settings, album.id)
            if not path:
                raise ResourceNotFoundError("Portada local no encontrada.")
            return path.read_bytes()

        url = album.remote_cover_url
        if not url and session_id:
            detail = self.spotify_store.fetch_album_detail(session_id, album.id)
            url = detail.remote_cover_url
        if not url:
            raise ResourceNotFoundError("URL de portada no disponible para este álbum.")

        content, _ = self._download_remote_cover(url)
        return content

    def get_cover_payload(
        self,
        album_id: str,
        session_id: str | None,
    ) -> tuple[Path | None, tuple[bytes, str, str] | None]:
        """Resolve cover either as a local Path or as remote (bytes, content_type, filename)."""
        if album_id.startswith("local_"):
            path = find_local_file_by_id(self.settings, album_id)
            if not path:
                raise ResourceNotFoundError("Imagen local no encontrada.")
            return path, None

        session = self.spotify_store.get_session(session_id)
        if not session:
            raise AuthRequiredError("Sesión requerida para acceder a portadas de Spotify.")

        target_album = next((alb for alb in session.cached_albums if alb.id == album_id), None)
        if target_album is None:
            try:
                target_album = self.spotify_store.fetch_album_detail(session.session_id, album_id)
            except Exception as exc:
                raise ResourceNotFoundError("Portada no encontrada.") from exc

        if not target_album.remote_cover_url:
            raise ResourceNotFoundError("Este álbum no tiene portada disponible.")

        content, content_type = self._download_remote_cover(target_album.remote_cover_url)
        filename = sanitize_filename(f"{target_album.name} - {target_album.artist}.jpg")
        return None, (content, content_type, filename)

    def build_selected_covers_zip(
        self,
        album_ids: list[str],
        source: LibrarySource,
        session_id: str | None,
    ) -> bytes:
        """Validate limits and package user-selected album covers into a ZIP archive."""
        unique_ids = list(dict.fromkeys(album_ids))
        if len(unique_ids) > self.settings.max_zip_albums:
            raise InvalidRequestError(
                f"Puedes descargar como máximo {self.settings.max_zip_albums} portadas por archivo ZIP."
            )

        albums, _ = self.resolve_albums(session_id, source=source, refresh=False)
        by_id = {alb.id: alb for alb in albums}
        selected = [by_id[album_id] for album_id in unique_ids if album_id in by_id]

        if not selected:
            raise InvalidRequestError(
                "Ninguno de los álbumes seleccionados está disponible en la fuente actual."
            )

        try:
            return build_covers_zip(
                albums=selected,
                image_loader=lambda alb: self.load_cover_bytes(alb, session_id),
            )
        except ValueError as exc:
            raise InvalidRequestError(str(exc)) from exc
