"""Studio endpoints for lyrics lookup, vinyl posters, and track/lyric cards."""

from __future__ import annotations

import logging

import requests
from fastapi import APIRouter, Cookie, Depends, Query
from fastapi.responses import Response

from app.context import SESSION_COOKIE_NAME, AppContext, get_context
from app.core.exceptions import ArtifyError, UpstreamServiceError
from app.schemas import LyricsLookupResponse, PosterRequest, TrackCardRequest
from app.services.library_service import sanitize_filename
from app.services.poster_service import generate_poster_png
from app.services.track_card_service import generate_track_card_png

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/studio", tags=["studio"])


@router.get("/lyrics", response_model=LyricsLookupResponse)
def get_track_lyrics(
    track_name: str = Query(..., min_length=1),
    artist_name: str = Query(..., min_length=1),
    album_name: str = Query(default=""),
    duration_seconds: int | None = Query(default=None, ge=1),
    ctx: AppContext = Depends(get_context),
) -> LyricsLookupResponse:
    """Look up synced or plain lyrics for a track using LRCLIB with SQLite caching."""
    try:
        return ctx.lyrics_cache.get_or_fetch(
            track_name=track_name,
            artist_name=artist_name,
            album_name=album_name or None,
            duration_seconds=duration_seconds,
        )
    except requests.RequestException as exc:
        logger.warning("Error conectando con LRCLIB: %s", exc)
        raise UpstreamServiceError("No se pudo conectar con el servicio de letras (LRCLIB).") from exc


@router.post("/poster")
def create_poster(
    payload: PosterRequest,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Generate a 1200x1800 minimalist vinyl-style album poster PNG."""
    album = ctx.catalog_service.resolve_album_for_studio(
        album_id=payload.album_id,
        source=payload.source,
        session_id=artify_session,
        require_tracks=payload.custom_tracks is None,
    )
    cover_bytes = ctx.catalog_service.load_cover_bytes(album, artify_session)

    try:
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
        logger.exception("Error renderizando póster para %s", album.id)
        raise ArtifyError("No se pudo generar el póster.", status_code=500) from exc

    filename = sanitize_filename(f"poster-{album.name}.png")
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post("/track-card")
def create_track_card(
    payload: TrackCardRequest,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Generate a shareable Track / Lyric Card PNG (1080x1080 or 1080x1920)."""
    album = ctx.catalog_service.resolve_album_for_studio(
        album_id=payload.album_id,
        source=payload.source,
        session_id=artify_session,
        require_tracks=True,
    )
    cover_bytes = ctx.catalog_service.load_cover_bytes(album, artify_session)

    try:
        png_bytes = generate_track_card_png(
            album=album,
            cover_bytes=cover_bytes,
            card_format=payload.format,
            theme=payload.theme,
            track_name=payload.track_name,
            artist_name=payload.artist_name,
            album_name=payload.album_name,
            lyrics=payload.lyrics,
            timestamp_current=payload.timestamp_current,
            duration_label=payload.duration_label,
            show_waveform=payload.show_waveform,
            show_palette=payload.show_palette,
        )
    except Exception as exc:
        logger.exception("Error renderizando tarjeta para %s", album.id)
        raise ArtifyError("No se pudo generar la tarjeta.", status_code=500) from exc

    label = payload.track_name or album.name
    filename = sanitize_filename(f"track-card-{label}.png")
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
