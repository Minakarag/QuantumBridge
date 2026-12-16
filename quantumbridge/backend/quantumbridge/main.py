"""FastAPI application factory.

Run with ``uv run uvicorn quantumbridge.main:app --reload`` from ``backend/``.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api.errors import register_error_handlers
from .api.routes import assessments, assets, catalog, migration, organizations
from .domain.assessment import DISCLAIMER, ENGINE_VERSION
from .persistence.database import Database

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(database_url: str | None = None, serve_frontend: bool = True) -> FastAPI:
    app = FastAPI(
        title="QuantumBridge API",
        version=__version__,
        description=(
            "Local-first post-quantum readiness and migration simulation over synthetic "
            "infrastructure. " + DISCLAIMER
        ),
    )
    app.state.db = Database(database_url)
    register_error_handlers(app)

    origins = os.environ.get(
        "QUANTUMBRIDGE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in origins if o.strip()],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok", "version": __version__, "engine_version": ENGINE_VERSION}

    for module in (catalog, organizations, assets, assessments, migration):
        app.include_router(module.router, prefix="/api")

    if serve_frontend and FRONTEND_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="static")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path == "api" or path.startswith("api/"):
                return JSONResponse(
                    status_code=404,
                    content={"error": {"type": "not_found", "message": "Unknown API route", "details": []}},
                )
            candidate = (FRONTEND_DIST / path).resolve()
            if path and candidate.is_file() and FRONTEND_DIST in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
