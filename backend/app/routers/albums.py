"""Thin HTTP endpoints for album gallery, cover proxy/download, and ZIP export."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Query
from fastapi.responses import FileResponse, Response

from app.context import SESSION_COOKIE_NAME, AppContext, get_context
from app.schemas import AlbumItem, AlbumsResponse, DownloadZipRequest

router = APIRouter(prefix="/api/albums", tags=["albums"])


@router.get("", response_model=AlbumsResponse)
def list_albums(
    source: Literal["auto", "local", "spotify"] = Query(default="auto"),
    search: str = Query(default=""),
    artist: str = Query(default=""),
    color_family: str = Query(default=""),
    sort: Literal["default", "title", "artist", "color", "brightness"] = Query(default="default"),
    refresh: bool = Query(default=False),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> AlbumsResponse:
    """Return filtered and sorted albums from the active source."""
    return ctx.catalog_service.list_albums(
        session_id=artify_session,
        source=source,
        search=search,
        artist=artist,
        color_family=color_family,
        sort=sort,
        refresh=refresh,
    )


@router.get("/{album_id}", response_model=AlbumItem)
def get_album_detail(
    album_id: str,
    source: Literal["auto", "local", "spotify"] = Query(default="auto"),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> AlbumItem:
    """Return detailed metadata (including Spotify tracklist when available)."""
    return ctx.catalog_service.get_album_detail(
        album_id=album_id,
        source=source,
        session_id=artify_session,
    )


@router.get("/{album_id}/cover")
def get_album_cover(
    album_id: str,
    download: bool = Query(default=False),
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Serve an album cover image from local disk or proxy it from Spotify CDN."""
    local_path, remote_payload = ctx.catalog_service.get_cover_payload(
        album_id=album_id,
        session_id=artify_session,
    )
    headers = {"Cache-Control": "public, max-age=86400"}
    if local_path is not None:
        if download:
            return FileResponse(local_path, filename=local_path.name, headers=headers)
        return FileResponse(local_path, headers=headers)

    assert remote_payload is not None
    content, content_type, filename = remote_payload
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return Response(content=content, media_type=content_type, headers=headers)


@router.post("/download-zip")
def download_selected_covers_zip(
    payload: DownloadZipRequest,
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Response:
    """Package the user-selected album covers into a downloadable ZIP archive."""
    zip_bytes = ctx.catalog_service.build_selected_covers_zip(
        album_ids=payload.album_ids,
        source=payload.source,
        session_id=artify_session,
    )
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="artify-portadas.zip"'},
    )
