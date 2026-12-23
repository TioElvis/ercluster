"""Student accounts and their stored 42 tokens."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core import crypto
from ...core.config import Settings
from ...core.search import LIKE_ESCAPE, like_pattern
from ...integrations.intra42 import oauth
from ...integrations.intra42.errors import IntraAuthRequired
from ...integrations.intra42.types import Me, TokenBundle
from .avatars import funny_avatar_url
from .models import PostNotify, User
from .schemas import AvatarStyle

_REFRESH_LEEWAY = timedelta(seconds=60)


def name_matches(pattern: str) -> ColumnElement[bool]:
    """Filter on login or display name, for a pattern from ``core.search``."""
    return or_(
        User.login.ilike(pattern, escape=LIKE_ESCAPE),
        User.display_name.ilike(pattern, escape=LIKE_ESCAPE),
    )


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await session.get(User, user_id)


async def get_by_login(session: AsyncSession, login: str) -> User | None:
    return await session.scalar(select(User).where(User.login == login))


async def by_ids(session: AsyncSession, user_ids: list[UUID]) -> list[User]:
    return list(await session.scalars(select(User).where(User.id.in_(user_ids))))


async def search(session: AsyncSession, q: str, limit: int) -> list[User]:
    """Students by login or name; nothing for a query too short to search."""
    pattern = like_pattern(q)
    if pattern is None:
        return []
    query = select(User).where(name_matches(pattern)).order_by(User.login).limit(limit)
    return list(await session.scalars(query))


async def directory_page(
    session: AsyncSession, q: str, page: int, page_size: int
) -> tuple[list[User], int, int, int]:
    """``(students, total, page, pages)``, by login. A short ``q`` lists everyone;
    ``page`` is clamped to the last one, so a stale number still shows something."""
    query = select(User)
    if (pattern := like_pattern(q)) is not None:
        query = query.where(name_matches(pattern))
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    pages = max(1, -(-total // page_size))
    page = min(max(1, page), pages)
    rows = await session.scalars(
        query.order_by(User.login).offset((page - 1) * page_size).limit(page_size)
    )
    return list(rows), total, page, pages


async def recently_updated(session: AsyncSession, limit: int) -> list[User]:
    query = select(User).order_by(User.updated_at.desc(), User.id).limit(limit)
    return list(await session.scalars(query))


async def ids_wanting_post_news(
    session: AsyncSession, author_id: UUID, follower_ids: list[UUID]
) -> list[UUID]:
    """Who to tell about a new post: those who want every post, and followers
    who want posts from people they follow. Never the author."""
    query = select(User.id).where(
        User.id != author_id,
        or_(
            User.notify_posts == PostNotify.ALL,
            and_(User.notify_posts == PostNotify.FOLLOWED, User.id.in_(follower_ids)),
        ),
    )
    return list(await session.scalars(query))


async def ids_wanting_comment_news(session: AsyncSession, user_ids: list[UUID]) -> set[UUID]:
    query = select(User.id).where(User.id.in_(user_ids), User.notify_comments)
    return set(await session.scalars(query))


async def set_notification_preferences(
    session: AsyncSession, user_id: UUID, changes: dict[str, object]
) -> User:
    user = await session.get_one(User, user_id)
    for name in ("notify_posts", "notify_comments", "notify_follows"):
        if changes.get(name) is not None:
            setattr(user, name, changes[name])
    await session.commit()
    return user


async def funny_avatars(session: AsyncSession, logins: list[str]) -> dict[str, str]:
    """``{login: picture URL}`` for those of ``logins`` who chose one here."""
    rows = await session.execute(
        select(User.login, User.funny_avatar_url).where(
            User.login.in_(logins), User.funny_avatar_url.is_not(None)
        )
    )
    return {login: url for login, url in rows.all()}


async def upsert_from_intra(session: AsyncSession, me: Me) -> User:
    """Create or update the account keyed by the 42 login (no commit)."""
    user = await session.scalar(select(User).where(User.login == me.login))
    if user is None:
        user = User(login=me.login)
        session.add(user)
    user.display_name = me.display_name
    user.campus = me.campus
    return user


def store_tokens(user: User, bundle: TokenBundle) -> None:
    """Encrypt and set the 42 tokens (no commit)."""
    user.intra_access_token_enc = crypto.encrypt(bundle.access_token)
    user.intra_refresh_token_enc = (
        crypto.encrypt(bundle.refresh_token) if bundle.refresh_token else None
    )
    user.intra_token_expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=max(0, bundle.expires_in)
    )


def _expired(user: User) -> bool:
    expires = user.intra_token_expires_at
    if expires is None:
        return True
    if expires.tzinfo is None:  # SQLite drops the timezone
        expires = expires.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) >= expires - _REFRESH_LEEWAY


async def valid_access_token(session: AsyncSession, settings: Settings, user: User) -> str:
    """The student's 42 token, refreshed and saved if it expired.

    Raises :class:`IntraAuthRequired` when the student must log in again.
    """
    if not _expired(user):
        enc = user.intra_access_token_enc
        if token := (crypto.decrypt(enc) if enc else None):
            return token
    enc = user.intra_refresh_token_enc
    refresh = crypto.decrypt(enc) if enc else None
    if not refresh:
        raise IntraAuthRequired("No refresh token on file")
    bundle = await oauth.refresh_token(settings, refresh)
    store_tokens(user, bundle)
    await session.commit()
    return bundle.access_token


async def set_funny_avatar(
    session: AsyncSession, user: User, style: AvatarStyle | None
) -> User:
    """A new funny picture, or back to the initials with ``None``."""
    row = await session.get_one(User, user.id)
    row.funny_avatar_url = None if style is None else funny_avatar_url(style)
    await session.commit()
    await session.refresh(row)
    return row
