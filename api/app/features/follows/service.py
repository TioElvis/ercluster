"""Who follows whom. Only students who have an account can be followed."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.errors import ConflictError, NotFoundError
from ..users import service as users
from .models import Follow


async def _target_id(session: AsyncSession, login: str) -> UUID:
    target = await users.get_by_login(session, login)
    if target is None:
        raise NotFoundError("Studente non trovato")
    return target.id


async def follow(session: AsyncSession, follower_id: UUID, login: str) -> tuple[UUID, bool]:
    """``(followee_id, created)``; following twice changes nothing."""
    target_id = await _target_id(session, login)
    if target_id == follower_id:
        raise ConflictError("Nun te poi seguì da solo.")
    if await session.get(Follow, (follower_id, target_id)) is not None:
        return target_id, False
    session.add(Follow(follower_id=follower_id, followee_id=target_id))
    try:
        await session.commit()
    except IntegrityError:  # the same follow arrived twice at once
        await session.rollback()
        return target_id, False
    return target_id, True


async def unfollow(session: AsyncSession, follower_id: UUID, login: str) -> None:
    edge = await session.get(Follow, (follower_id, await _target_id(session, login)))
    if edge is not None:
        await session.delete(edge)
        await session.commit()


async def follower_ids(session: AsyncSession, user_id: UUID) -> list[UUID]:
    query = select(Follow.follower_id).where(Follow.followee_id == user_id)
    return list(await session.scalars(query))


async def follower_counts(session: AsyncSession) -> dict[UUID, int]:
    rows = await session.execute(
        select(Follow.followee_id, func.count()).group_by(Follow.followee_id)
    )
    return {user_id: count for user_id, count in rows.all()}


async def relation(
    session: AsyncSession, user_id: UUID, viewer_id: UUID
) -> tuple[int, int, bool]:
    """``(followers, following, viewer_is_following)`` of ``user_id``."""
    total = select(func.count()).select_from(Follow)
    followers = await session.scalar(total.where(Follow.followee_id == user_id))
    following = await session.scalar(total.where(Follow.follower_id == user_id))
    edge = await session.get(Follow, (viewer_id, user_id))
    return followers or 0, following or 0, edge is not None
