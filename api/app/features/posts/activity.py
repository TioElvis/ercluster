"""Who did how much on the board, for profiles and leaderboards."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Comment, Post, PostLike, PostRSVP


@dataclass(frozen=True)
class Activity:
    posts: int
    comments: int
    daje_received: int  # own likes included
    rsvps: int


async def _per_student(session: AsyncSession, query: Select) -> dict[UUID, int]:
    return {user_id: count for user_id, count in (await session.execute(query)).all()}


async def posts_by_author(session: AsyncSession) -> dict[UUID, int]:
    return await _per_student(
        session, select(Post.author_id, func.count()).group_by(Post.author_id)
    )


async def comments_by_author(session: AsyncSession) -> dict[UUID, int]:
    return await _per_student(
        session, select(Comment.author_id, func.count()).group_by(Comment.author_id)
    )


async def daje_by_author(session: AsyncSession) -> dict[UUID, int]:
    """Likes received; liking your own post doesn't count in the ranking."""
    return await _per_student(
        session,
        select(Post.author_id, func.count())
        .join(PostLike, PostLike.post_id == Post.id)
        .where(PostLike.user_id != Post.author_id)
        .group_by(Post.author_id),
    )


async def of_student(session: AsyncSession, user_id: UUID) -> Activity:
    async def count(query: Select) -> int:
        return await session.scalar(query) or 0

    total = select(func.count())
    return Activity(
        posts=await count(total.select_from(Post).where(Post.author_id == user_id)),
        comments=await count(total.select_from(Comment).where(Comment.author_id == user_id)),
        daje_received=await count(
            total.select_from(PostLike)
            .join(Post, Post.id == PostLike.post_id)
            .where(Post.author_id == user_id)
        ),
        rsvps=await count(total.select_from(PostRSVP).where(PostRSVP.user_id == user_id)),
    )
