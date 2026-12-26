"""Spotify OAuth and session status endpoints."""

from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse

from app.context import SESSION_COOKIE_NAME, AppContext, get_context
from app.schemas import AuthStatus
from app.services.library_service import count_local_albums

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/status", response_model=AuthStatus)
def auth_status(
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> AuthStatus:
    """Return Spotify connection status, configured redirect URI, and local album count."""
    session = ctx.spotify_store.get_session(artify_session)
    return AuthStatus(
        authenticated=session is not None,
        spotify_configured=ctx.settings.spotify_configured,
        redirect_uri=ctx.settings.redirect_uri,
        user=session.user if session else None,
        local_album_count=count_local_albums(ctx.settings),
    )


@router.get("/login")
def login(ctx: AppContext = Depends(get_context)) -> RedirectResponse:
    """Redirect the browser to Spotify's OAuth consent screen."""
    try:
        auth_url = ctx.spotify_store.create_login_url()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(url=auth_url, status_code=302)


@router.get("/callback")
def callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    ctx: AppContext = Depends(get_context),
) -> RedirectResponse:
    """Handle Spotify OAuth callback, set HttpOnly session cookie, and redirect to frontend."""
    frontend = ctx.settings.frontend_url.rstrip("/")
    if error:
        return RedirectResponse(url=f"{frontend}/?auth_error={quote(error)}", status_code=302)
    if not code or not state:
        return RedirectResponse(url=f"{frontend}/?auth_error=missing_code_or_state", status_code=302)

    try:
        session = ctx.spotify_store.complete_login(code=code, state=state)
    except Exception:
        return RedirectResponse(url=f"{frontend}/?auth_error=oauth_exchange_failed", status_code=302)

    response = RedirectResponse(url=f"{frontend}/?connected=1", status_code=302)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session.session_id,
        httponly=True,
        secure=ctx.settings.effective_cookie_secure,
        samesite="lax",
        max_age=ctx.settings.session_ttl_seconds,
        path="/",
    )
    return response


@router.post("/logout")
def logout(
    ctx: AppContext = Depends(get_context),
    artify_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> JSONResponse:
    """Clear current Spotify session and remove cookie."""
    ctx.spotify_store.logout(artify_session)
    response = JSONResponse({"ok": True})
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=ctx.settings.effective_cookie_secure,
        samesite="lax",
    )
    return response
