"""Application factory. Settings are loaded here, so a bad environment stops
the server at startup."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from . import __version__
from .core.config import get_settings
from .core.error_handlers import register_error_handlers
from .core.middleware import register_middleware
from .features.auth import router as auth
from .features.content import router as content
from .features.events import router as events
from .features.follows import router as follows
from .features.leaderboards import router as leaderboards
from .features.notifications import router as notifications
from .features.posts import comments_router as comments
from .features.posts import polls_router as polls
from .features.posts import router as posts
from .features.profiles import router as profiles
from .features.realtime import router as realtime
from .features.students import router as students
from .features.users import router as users

logger = logging.getLogger("app")
if not logger.handlers:  # uvicorn only configures its own loggers
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s: %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ercluster API",
        description="Web app of a student community in Rome.",
        version=__version__,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
    )
    register_middleware(app, settings)
    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(content.router)
    app.include_router(posts.router)
    app.include_router(comments.router)
    app.include_router(polls.router)
    app.include_router(events.router)
    app.include_router(follows.router)
    app.include_router(notifications.router)
    app.include_router(students.router)
    app.include_router(leaderboards.router)
    app.include_router(profiles.router)
    app.include_router(realtime.router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "ercluster-api", "version": __version__}

    logger.info("TRUSTED_PROXY_HOPS=%s", settings.trusted_proxy_hops)
    return app


app = create_app()
