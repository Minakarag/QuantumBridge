"""Translate service errors into consistent JSON error responses."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from ..services.errors import ConflictError, NotFoundError, ServiceError, ValidationFailed


def _error(status: int, kind: str, message: str, details: list | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"type": kind, "message": message, "details": details or []}},
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    async def _not_found(_: Request, exc: NotFoundError):
        return _error(404, "not_found", str(exc))

    @app.exception_handler(ConflictError)
    async def _conflict(_: Request, exc: ConflictError):
        return _error(409, "conflict", str(exc))

    @app.exception_handler(ValidationFailed)
    async def _invalid(_: Request, exc: ValidationFailed):
        return _error(422, "validation_failed", str(exc), exc.details)

    @app.exception_handler(ServiceError)
    async def _service(_: Request, exc: ServiceError):  # pragma: no cover - fallback
        return _error(400, "error", str(exc))

    @app.exception_handler(IntegrityError)
    async def _integrity(_: Request, exc: IntegrityError):  # pragma: no cover - fallback
        return _error(409, "conflict", "Database constraint violated")
