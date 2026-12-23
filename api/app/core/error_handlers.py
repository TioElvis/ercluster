"""Turn errors into JSON responses that never leak internals."""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .errors import (
    ConflictError,
    ContentUnavailableError,
    ForbiddenError,
    NotFoundError,
    ServiceError,
)

logger = logging.getLogger("app")

_DOMAIN_ERRORS: dict[type[ServiceError], tuple[int, str]] = {
    NotFoundError: (404, "Non trovato."),
    ForbiddenError: (403, "Nun te po' permette: è roba d'altri."),
    ConflictError: (409, "Nun se po' fà: c'è 'n conflitto."),
    ContentUnavailableError: (502, "Contenuti non disponibili."),
}


async def _domain(request: Request, exc: ServiceError) -> JSONResponse:
    status_code, fallback = _DOMAIN_ERRORS[type(exc)]
    return JSONResponse(status_code=status_code, content={"detail": str(exc) or fallback})


async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Keep only JSON-safe fields; ``ctx`` may hold exception objects.
    errors = [
        {"loc": [str(p) for p in e.get("loc", [])], "msg": e.get("msg"), "type": e.get("type")}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": "Dati non validi.", "errors": errors})


async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = uuid.uuid4().hex
    logger.exception("Unhandled error [%s]", correlation_id)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Ao, 'nte impanicà! Qualcosa è andato storto.",
            "correlation_id": correlation_id,
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    for error in _DOMAIN_ERRORS:
        app.add_exception_handler(error, _domain)
    app.add_exception_handler(RequestValidationError, _validation)
    app.add_exception_handler(StarletteHTTPException, _http)
    app.add_exception_handler(Exception, _unhandled)
