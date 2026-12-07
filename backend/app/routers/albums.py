"""Albums gallery, cover proxy/download, and full Spotify-to-disk sync endpoints."""

from __future__ import annotations

from typing import Literal, Optional

import requests
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response

from app.context import AppContext, SESSION_COOKIE_NAME, get_context
from app.models import AlbumItem, SyncRequest, SyncResult
from app.services.color_service import rainbow_sort_key
from app.services.library_service import (
    find_local_file_by_id,
    sanitize_filename,
    scan_local_albums,
    sync_albums_to_disk,
)

router = APIRouter(prefix="/api/albums", tags=["albums"])


def resolve_albums_for_source(
    ctx: AppContext,
    session_id: Optional[str],
    source: Literal["auto", "local", "spotify"] = "auto",
    refresh: bool = False,
) -> tuple[list[AlbumItem], Literal["local", "spotify"]]:
    """Load albums from Spotify (when requested/authenticated) or local downloads/."""
    session = ctx.spotify_store.get_session(session_id)

    if source == "spotify":
        if not session:
            raise HTTPException(status_code=401, detail="Conecta tu cuenta de Spotify para ver tu biblioteca en línea.")
        try:
            return ctx.spotify_store.fetch_all_saved_albums(session.session_id, refresh=refresh), "spotify"
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Error al consultar Spotify: {exc}") from exc

    if source == "auto" and session is not None:
        try:
            return ctx.spotify_store.fetch_all_saved_albums(session.session_id, refresh=refresh), "spotify"
        except Exception:
            # Fall back seamlessly to local library if Spotify session fails
            pass

    return scan_local_albums(ctx.settings, ctx.color_cache), "local"


def load_album_cover_bytes(ctx: AppContext, album: AlbumItem, session_id: Optional[str]) -> bytes:
    """Load raw cover bytes for either a local file or a Spotify album."""
    if album.source == "local" or album.id.startswith("local_"):
        path = find_local_file_by_id(ctx.settings, album.id)
        if not path:
            raise FileNotFoundError(f"Portada local no encontrada para {album.id}")
        return path.read_bytes()

    url = album.remote_cover_url
    if not url and session_id:
        detail = ctx.spotify_store.fetch_album_detail(session_id, album.id)
        url = detail.remote_cover_url
    if not url:
        raise FileNotFoundError(f"URL de portada no disponible para {album.id}")
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.content


@router.get("")
def list_albums(
    source: Literal["auto", "local", "spotify"] = Query(default="auto"),
    search: str = Query(default=""),
    artist: str = Query(default=""),
    color_family: str = Query(default=""),
    sort: Literal["default", "title", "artist", "color", "brightness"] = Query(default="default"),
    refresh: bool = Query(default=False),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> dict:
    """Return filtered and sorted albums from the active source."""
    albums, resolved_source = resolve_albums_for_source(ctx, artify_session, source=source, refresh=refresh)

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

    return {
        "source": resolved_source,
        "total": len(albums),
        "count": len(filtered),
        "artists": available_artists,
        "items": [alb.model_dump() for alb in filtered],
    }


@router.get("/{album_id}", response_model=AlbumItem)
def get_album_detail(
    album_id: str,
    source: Literal["auto", "local", "spotify"] = Query(default="auto"),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> AlbumItem:
    """Return detailed metadata (including Spotify tracklist when available)."""
    if album_id.startswith("local_") or source == "local":
        for alb in scan_local_albums(ctx.settings, ctx.color_cache):
            if alb.id == album_id:
                return alb
        raise HTTPException(status_code=404, detail="Álbum local no encontrado.")

    session = ctx.spotify_store.get_session(artify_session)
    if not session:
        raise HTTPException(status_code=401, detail="Conecta tu cuenta de Spotify para ver detalles de este álbum.")

    try:
        return ctx.spotify_store.fetch_album_detail(session.session_id, album_id)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"No se pudo obtener el álbum: {exc}") from exc


@router.get("/{album_id}/cover")
def get_album_cover(
    album_id: str,
    download: bool = Query(default=False),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Serve an album cover image from local disk or proxy it from Spotify CDN."""
    if album_id.startswith("local_"):
        path = find_local_file_by_id(ctx.settings, album_id)
        if not path:
            raise HTTPException(status_code=404, detail="Imagen local no encontrada.")
        headers = {"Cache-Control": "public, max-age=86400"}
        if download:
            return FileResponse(path, filename=path.name, headers=headers)
        return FileResponse(path, headers=headers)

    session = ctx.spotify_store.get_session(artify_session)
    if not session:
        raise HTTPException(status_code=401, detail="Sesión requerida para acceder a portadas de Spotify.")

    target_album: Optional[AlbumItem] = None
    for alb in session.cached_albums:
        if alb.id == album_id:
            target_album = alb
            break

    if target_album is None:
        try:
            target_album = ctx.spotify_store.fetch_album_detail(session.session_id, album_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail="Portada no encontrada.") from exc

    if not target_album.remote_cover_url:
        raise HTTPException(status_code=404, detail="Este álbum no tiene portada disponible.")

    try:
        resp = requests.get(target_album.remote_cover_url, timeout=15)
        resp.raise_for_status()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Error al descargar portada desde Spotify: {exc}") from exc

    content_type = resp.headers.get("Content-Type", "image/jpeg")
    filename = sanitize_filename(f"{target_album.name} - {target_album.artist}.jpg")
    headers = {"Cache-Control": "public, max-age=86400"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return Response(content=resp.content, media_type=content_type, headers=headers)


@router.post("/sync", response_model=SyncResult)
def sync_spotify_to_local(
    body: SyncRequest | None = None,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> SyncResult:
    """Sync the full paginated Spotify saved-albums library to local downloads/."""
    session = ctx.spotify_store.get_session(artify_session)
    if not session:
        raise HTTPException(status_code=401, detail="Conecta tu cuenta de Spotify para sincronizar tu biblioteca.")

    try:
        spotify_albums = ctx.spotify_store.fetch_all_saved_albums(session.session_id, refresh=True)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"No se pudo obtener la biblioteca de Spotify: {exc}") from exc

    prune = body.prune_removed if body else False
    return sync_albums_to_disk(ctx.settings, spotify_albums, prune_removed=prune)
