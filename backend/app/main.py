"""FastAPI application entrypoint for Artify Web App."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.context import AppContext
from app.routers import albums, auth, studio


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    ctx = AppContext(settings=settings)
    app = FastAPI(
        title="Artify Studio API",
        version="2.0.0",
        description="API para galería de portadas musicales, collages/wallpapers y pósters estilo vinilo.",
    )
    app.state.ctx = ctx

    allowed_origins = list(
        {
            ctx.settings.frontend_url.rstrip("/"),
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        }
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(albums.router)
    app.include_router(studio.router)
    return app


app = create_app()
