"""Studio endpoints for generating PNG collages, wallpapers, and vinyl posters."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException
from fastapi.responses import Response

from app.context import AppContext, SESSION_COOKIE_NAME, get_context
from app.models import AlbumItem, CollageRequest, PosterRequest
from app.routers.albums import load_album_cover_bytes, resolve_albums_for_source
from app.services.collage_service import generate_collage_png
from app.services.library_service import sanitize_filename
from app.services.poster_service import generate_poster_png

router = APIRouter(prefix="/api/studio", tags=["studio"])


@router.post("/collage")
def create_collage(
    payload: CollageRequest,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Generate a high-resolution PNG collage or wallpaper."""
    albums, _ = resolve_albums_for_source(ctx, artify_session, source=payload.source, refresh=False)

    if payload.album_ids:
        wanted = set(payload.album_ids)
        by_id = {alb.id: alb for alb in albums}
        selected = [by_id[aid] for aid in payload.album_ids if aid in by_id]
        # Fallback in case some IDs weren't matched in order
        if not selected:
            selected = [alb for alb in albums if alb.id in wanted]
        albums = selected

    if not albums:
        raise HTTPException(status_code=400, detail="No hay álbumes seleccionados o disponibles para el collage.")

    try:
        png_bytes = generate_collage_png(
            albums=albums,
            image_loader=lambda alb: load_album_cover_bytes(ctx, alb, artify_session),
            preset=payload.preset,
            order=payload.order,
            gap=payload.gap,
            background_color=payload.background_color,
            show_labels=payload.show_labels,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al generar el collage: {exc}") from exc

    filename = sanitize_filename(f"artify-{payload.preset}.png")
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post("/poster")
def create_poster(
    payload: PosterRequest,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Generate a 1200x1800 minimalist vinyl-style album poster PNG."""
    albums, resolved_source = resolve_albums_for_source(
        ctx, artify_session, source=payload.source, refresh=False
    )

    album: Optional[AlbumItem] = next((alb for alb in albums if alb.id == payload.album_id), None)

    # If the user selected a Spotify album and didn't override tracks, fetch full detail for tracklist
    if album is None and not payload.album_id.startswith("local_") and artify_session:
        try:
            album = ctx.spotify_store.fetch_album_detail(artify_session, payload.album_id)
        except Exception:
            album = None
    elif (
        album is not None
        and resolved_source == "spotify"
        and not album.tracks
        and payload.custom_tracks is None
        and artify_session
    ):
        try:
            album = ctx.spotify_store.fetch_album_detail(artify_session, album.id)
        except Exception:
            pass

    if album is None:
        raise HTTPException(status_code=404, detail="Álbum no encontrado para generar el póster.")

    try:
        cover_bytes = load_album_cover_bytes(ctx, album, artify_session)
        png_bytes = generate_poster_png(
            album=album,
            cover_bytes=cover_bytes,
            theme=payload.theme,
            custom_title=payload.custom_title,
            custom_artist=payload.custom_artist,
            custom_year=payload.custom_year,
            custom_tracks=payload.custom_tracks,
            show_palette_hex=payload.show_palette_hex,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al generar el póster: {exc}") from exc

    filename = sanitize_filename(f"poster-{album.name}.png")
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
