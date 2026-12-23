"""Shared fixtures. Tests are hermetic: they never read ``api/.env``."""

from __future__ import annotations

import os

from cryptography.fernet import Fernet

# Set the required environment BEFORE the app is imported.
TEST_ENV = {
    "ENV": "development",
    "FRONTEND_URL": "http://localhost:3000",
    "FORTY_TWO_UID": "test-uid",
    "FORTY_TWO_SECRET": "test-secret",
    "FORTY_TWO_CALLBACK_URL": "http://localhost:9000/auth/callback",
    "FORTY_TWO_CAMPUS_ID": "61",
    "JWT_SECRET": "test-secret-key-not-for-production-use-only",
    "TOKEN_ENCRYPTION_KEY": Fernet.generate_key().decode(),
    "DATABASE_URL": "sqlite+aiosqlite://",
    "DIRECT_URL": "sqlite+aiosqlite://",
    "GITHUB_REPO": "owner/content",
    "GITHUB_BRANCH": "main",
    "GITHUB_WRITE_TOKEN": "test-token",
}
os.environ.update(TEST_ENV)

from app.core.config import Settings  # noqa: E402

Settings.model_config["env_file"] = None

from dataclasses import dataclass  # noqa: E402

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core import ratelimit  # noqa: E402
from app.core.database import configure_engine, get_sessionmaker  # noqa: E402
from app.features.auth.deps import get_current_user  # noqa: E402
from app.main import create_app  # noqa: E402
from app.registry import Base, User  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    """Limits are keyed by user id / IP, which repeat across tests."""
    for limiter in ratelimit.ALL_LIMITERS:
        limiter.reset()


@pytest_asyncio.fixture
async def engine():
    """An in-memory database with every table and foreign keys enforced."""
    eng = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(
        eng.sync_engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON")
    )
    configure_engine(eng)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def anon():
    """A client with no session, against the real app."""
    app = create_app()

    @app.post("/_echo")
    async def _echo(body: dict) -> dict:
        return body

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def users(engine) -> dict[str, User]:
    async with get_sessionmaker()() as session:
        people = [User(login="alice", display_name="Alice"), User(login="bob", display_name="Bob")]
        session.add_all(people)
        await session.commit()
    return {person.login: person for person in people}


@dataclass
class AuthContext:
    """Lets a test choose which seeded user is logged in."""

    current: User


@pytest_asyncio.fixture
async def client(users):
    """A client logged in as alice (change ``client.auth_ctx.current``)."""
    app = create_app()
    ctx = AuthContext(current=users["alice"])

    async def _current_user() -> User:
        async with get_sessionmaker()() as session:
            return await session.get(User, ctx.current.id)

    app.dependency_overrides[get_current_user] = _current_user
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.auth_ctx = ctx  # type: ignore[attr-defined]
        yield c
