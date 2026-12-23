"""Comment threads."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.errors import ForbiddenError, NotFoundError
from ..users.models import User
from .models import Comment, Post
from .schemas import CommentCreate, CommentOut


def to_out(comment: Comment, viewer_id: UUID, reply_to: str | None = None) -> CommentOut:
    out = CommentOut.model_validate(comment)
    out.is_mine = comment.author_id == viewer_id
    out.reply_to = reply_to
    return out


async def add(
    session: AsyncSession, *, post_id: UUID, author: User, data: CommentCreate
) -> CommentOut:
    if await session.get(Post, post_id) is None:
        raise NotFoundError("Post non trovato.")
    reply_to = None
    if data.parent_id is not None:
        parent = await session.get(
            Comment, data.parent_id, options=[selectinload(Comment.author)]
        )
        if parent is None or parent.post_id != post_id:
            raise NotFoundError("Commento non trovato.")
        reply_to = parent.author.login
    comment = Comment(
        post_id=post_id, author_id=author.id, content=data.content, parent_id=data.parent_id
    )
    session.add(comment)
    await session.commit()
    await session.refresh(comment, attribute_names=["author", "created_at", "author_id"])
    return to_out(comment, author.id, reply_to=reply_to)


async def delete(session: AsyncSession, *, comment_id: UUID, user_id: UUID) -> UUID:
    """Delete the caller's own comment; return its post id."""
    comment = await session.get(Comment, comment_id)
    if comment is None:
        raise NotFoundError("Commento non trovato.")
    if comment.author_id != user_id:
        raise ForbiddenError("Puoi cancellare solo i tuoi commenti.")
    post_id = comment.post_id
    await session.delete(comment)
    await session.commit()
    return post_id


async def recipients(
    session: AsyncSession, post_id: UUID, parent_id: UUID | None
) -> tuple[UUID | None, UUID | None]:
    """The authors of the post and of the comment being replied to."""
    post = await session.get(Post, post_id)
    parent = await session.get(Comment, parent_id) if parent_id else None
    return (post.author_id if post else None, parent.author_id if parent else None)


async def count(session: AsyncSession, post_id: UUID) -> int:
    total = await session.scalar(
        select(func.count(Comment.id)).where(Comment.post_id == post_id)
    )
    return int(total or 0)
