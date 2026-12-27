"""FastAPI application entrypoint with strict local security headers."""

from __future__ import annotations

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from nammasteru.api.deps import build_container
from nammasteru.api.routes import assessments, auth, curriculum, health, profiles, renders, scripts
from nammasteru.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the Nammasteru Stage 1 FastAPI application."""
    app = FastAPI(
        title="Nammasteru Orchestrator API",
        version="0.1.0",
        description="Offline Syllabus Animation Platform - Layer 2 & 3 (Stage 1: Content & Modular Scripting)",
    )
    app.state.container = build_container(settings)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; media-src 'self'; style-src 'self' 'unsafe-inline'"
        )
        return response

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(curriculum.router)
    app.include_router(scripts.router)
    app.include_router(profiles.router)
    app.include_router(renders.router)
    app.include_router(assessments.router)
    return app


app = create_app()
