"""In-app notifications: who gets one, reading them, and the retention window."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.config import Settings
from ..follows import service as follows
from ..posts import comments
from ..users import service as users
from .models import Notification, NotificationType
from .schemas import NotificationOut, NotificationPage

# Old notifications are hidden at once and deleted at most this often.
_PURGE_EVERY_SECONDS = 3600.0
# Far in the past: time.monotonic() can be small just after boot.
_last_purge = -1e9


async def _create(session: AsyncSession, rows: list[Notification]) -> list[UUID]:
    """Save and return the new ids, ready for push delivery."""
    if not rows:
        return []
    session.add_all(rows)
    await session.commit()
    return [row.id for row in rows]


async def post_published(session: AsyncSession, post_id: UUID, author_id: UUID) -> list[UUID]:
    followers = await follows.follower_ids(session, author_id)
    return await _create(
        session,
        [
            Notification(
                recipient_id=recipient,
                actor_id=author_id,
                type=NotificationType.POST,
                post_id=post_id,
            )
            for recipient in await users.ids_wanting_post_news(session, author_id, followers)
        ],
    )


async def comment_added(
    session: AsyncSession, post_id: UUID, actor_id: UUID, parent_id: UUID | None
) -> list[UUID]:
    """The post's author hears of a comment; the parent's author of a reply.
    Nobody twice, and never about themselves."""
    post_author, parent_author = await comments.recipients(session, post_id, parent_id)
    wanted: dict[UUID, NotificationType] = {}
    if parent_author is not None:
        wanted[parent_author] = NotificationType.REPLY
    if post_author is not None:
        wanted[post_author] = NotificationType.COMMENT
    wanted.pop(actor_id, None)
    interested = await users.ids_wanting_comment_news(session, list(wanted))
    return await _create(
        session,
        [
            Notification(recipient_id=recipient, actor_id=actor_id, type=kind, post_id=post_id)
            for recipient, kind in wanted.items()
            if recipient in interested
        ],
    )


async def followed(session: AsyncSession, followee_id: UUID, actor_id: UUID) -> list[UUID]:
    followee = await users.get_by_id(session, followee_id)
    if followee is None or not followee.notify_follows:
        return []
    return await _create(
        session,
        [
            Notification(
                recipient_id=followee_id, actor_id=actor_id, type=NotificationType.FOLLOW
            )
        ],
    )


def _cutoff(settings: Settings) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=settings.notification_retention_days)


async def _maybe_purge(session: AsyncSession, settings: Settings) -> None:
    global _last_purge
    now = time.monotonic()
    if now - _last_purge < _PURGE_EVERY_SECONDS:
        return
    _last_purge = now
    await session.execute(
        delete(Notification).where(Notification.created_at < _cutoff(settings))
    )
    await session.commit()


async def unread_count(session: AsyncSession, settings: Settings, user_id: UUID) -> int:
    # The header bell polls this, so old rows go away without opening the list.
    await _maybe_purge(session, settings)
    query = select(func.count(Notification.id)).where(
        Notification.recipient_id == user_id,
        Notification.is_read.is_(False),
        Notification.created_at >= _cutoff(settings),
    )
    return await session.scalar(query) or 0


async def list_page(
    session: AsyncSession,
    settings: Settings,
    user_id: UUID,
    *,
    kinds: tuple[NotificationType, ...] = (),
    cursor: UUID | None = None,
    limit: int = 20,
) -> NotificationPage:
    """Newest first, keyset-paginated on ``(created_at, id)``."""
    unread = await unread_count(session, settings, user_id)  # also purges
    query = (
        select(Notification)
        .options(selectinload(Notification.actor))
        .where(
            Notification.recipient_id == user_id,
            Notification.created_at >= _cutoff(settings),
        )
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit + 1)
    )
    if kinds:
        query = query.where(Notification.type.in_(kinds))
    if cursor is not None:
        at = select(Notification.created_at).where(Notification.id == cursor).scalar_subquery()
        query = query.where(
            or_(
                Notification.created_at < at,
                and_(Notification.created_at == at, Notification.id < cursor),
            )
        )
    rows = list(await session.scalars(query))
    items = [NotificationOut.model_validate(row) for row in rows[:limit]]
    return NotificationPage(
        items=items,
        next_cursor=items[-1].id if len(rows) > limit else None,
        unread=unread,
    )


async def mark_all_read(session: AsyncSession, user_id: UUID) -> None:
    await session.execute(
        update(Notification)
        .where(Notification.recipient_id == user_id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await session.commit()
