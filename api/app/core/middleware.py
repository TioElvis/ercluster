"""Request guard and security headers."""

from __future__ import annotations

import json

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings

MAX_BODY_BYTES = 1 * 1024 * 1024  # 1 MiB
UPLOAD_PATH = "/content/contribute"  # the only route allowed a larger body


def max_body_bytes(path: str, settings: Settings) -> int:
    if path != UPLOAD_PATH:
        return MAX_BODY_BYTES
    # Twice the file limit leaves room for base64 / JSON escaping.
    return max(MAX_BODY_BYTES, 2 * settings.max_upload_bytes + 64 * 1024)


class _TooLarge(BaseException):  # not Exception: FastAPI turns those into a 400
    """Raised from ``receive`` once a request body passes its cap."""


class RequestGuardMiddleware:
    """Pure-ASGI guard run before routing:

    * caps the body by bytes actually received (a chunked upload has no
      ``Content-Length``);
    * rejects writes whose ``Origin`` is not the web app (browsers always send
      it; API clients send none).
    """

    _WRITE_METHODS = frozenset({"POST", "PATCH", "PUT", "DELETE"})

    def __init__(self, app, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        self._allowed = set(settings.cors_origins)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        limit = max_body_bytes(scope["path"], self.settings)

        if scope["method"] in self._WRITE_METHODS:
            origin = headers.get("origin")
            if origin is not None and origin.rstrip("/") not in self._allowed:
                await self._reply(send, 403, "Origine non consentita.")
                return

        declared = headers.get("content-length")
        if declared is not None:
            try:
                too_big = int(declared) > limit
            except ValueError:
                await self._reply(send, 400, "Content-Length non valido.")
                return
            if too_big:
                await self._reply(send, 413, "Richiesta troppo grande.")
                return

        received = 0
        started = False

        async def counting_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise _TooLarge
            return message

        async def tracking_send(message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, counting_receive, tracking_send)
        except _TooLarge:
            if not started:
                await self._reply(send, 413, "Richiesta troppo grande.")

    @staticmethod
    async def _reply(send, status_code: int, detail: str) -> None:
        body = json.dumps({"detail": detail}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


def register_middleware(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(RequestGuardMiddleware, settings=settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def _secure_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        # The web app embeds content files (inline PDFs); that endpoint sets its
        # own frame-ancestors CSP. Everything else can't be framed.
        path = request.url.path
        if not (path.startswith("/content/") and path.endswith("/file")):
            response.headers.setdefault("X-Frame-Options", "DENY")
        # The interactive docs (development only) load scripts and styles.
        if not (path == "/docs" and not settings.is_production):
            response.headers.setdefault(
                "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
            )
        if settings.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
            )
        return response
