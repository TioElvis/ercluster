"""The board: feed, search, detail, ownership-guarded changes and likes."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.errors import ForbiddenError, NotFoundError
from ...core.search import LIKE_ESCAPE, like_pattern
from ..users import service as users
from ..users.models import User
from . import comments, polls
from .models import (
    Comment,
    PollMode,
    PollOption,
    Post,
    PostCategory,
    PostLike,
    PostRSVP,
    PostType,
)
from .schemas import LikeState, PostCreate, PostDetail, PostOut, PostPage, PostUpdate

MAX_PAGE_SIZE = 100


def _search_clause(q: str) -> ColumnElement[bool] | None:
    """Match title, description, author or any comment (EXISTS, so a post never
    appears twice)."""
    pattern = like_pattern(q)
    if pattern is None:
        return None
    return or_(
        Post.title.ilike(pattern, escape=LIKE_ESCAPE),
        Post.content.ilike(pattern, escape=LIKE_ESCAPE),
        Post.author.has(users.name_matches(pattern)),
        exists().where(
            Comment.post_id == Post.id, Comment.content.ilike(pattern, escape=LIKE_ESCAPE)
        ),
    )


def _base_query(viewer_id: UUID) -> Select:
    likes = select(func.count()).select_from(PostLike).where(PostLike.post_id == Post.id)
    comment_count = select(func.count(Comment.id)).where(Comment.post_id == Post.id)
    liked = exists().where(PostLike.post_id == Post.id, PostLike.user_id == viewer_id)
    rsvps = select(func.count()).select_from(PostRSVP).where(PostRSVP.post_id == Post.id)
    joined = exists().where(PostRSVP.post_id == Post.id, PostRSVP.user_id == viewer_id)
    return select(
        Post,
        likes.correlate(Post).scalar_subquery().label("like_count"),
        comment_count.correlate(Post).scalar_subquery().label("comment_count"),
        liked.correlate(Post).label("liked_by_me"),
        rsvps.correlate(Post).scalar_subquery().label("rsvp_count"),
        joined.correlate(Post).label("joined_by_me"),
    ).options(selectinload(Post.author), selectinload(Post.poll_options))


def _to_out(row, viewer_id: UUID) -> PostOut:
    post: Post = row[0]
    out = PostOut.model_validate(post)
    out.like_count = int(row.like_count or 0)
    out.comment_count = int(row.comment_count or 0)
    out.liked_by_me = bool(row.liked_by_me)
    out.is_mine = post.author_id == viewer_id
    out.rsvp_count = int(row.rsvp_count or 0)
    out.joined_by_me = bool(row.joined_by_me)
    out.rsvp_full = (
        post.max_participants is not None and out.rsvp_count >= post.max_participants
    )
    return out


async def list_posts(
    session: AsyncSession,
    *,
    viewer_id: UUID,
    categories: list[PostCategory] | None = None,
    post_type: PostType | None = None,
    q: str | None = None,
    cursor: UUID | None = None,
    limit: int = 20,
) -> PostPage:
    """Newest first, keyset-paginated on ``(created_at, id)``. ``cursor`` is the
    last post seen; an unknown one gives an empty page."""
    limit = max(1, min(limit, MAX_PAGE_SIZE))
    query = _base_query(viewer_id).order_by(Post.created_at.desc(), Post.id.desc())
    if categories:
        query = query.where(Post.category.in_(categories))
    if post_type is not None:
        query = query.where(Post.post_type == post_type)
    if q and (clause := _search_clause(q)) is not None:
        query = query.where(clause)
    if cursor is not None:
        at = select(Post.created_at).where(Post.id == cursor).scalar_subquery()
        query = query.where(
            or_(Post.created_at < at, and_(Post.created_at == at, Post.id < cursor))
        )
    rows = (await session.execute(query.limit(limit + 1))).all()
    items = [_to_out(row, viewer_id) for row in rows[:limit]]
    await polls.attach_votes(session, items, viewer_id)
    return PostPage(items=items, next_cursor=items[-1].id if len(rows) > limit else None)


async def get_detail(session: AsyncSession, *, post_id: UUID, viewer_id: UUID) -> PostDetail:
    query = (
        _base_query(viewer_id)
        .where(Post.id == post_id)
        .options(selectinload(Post.comments).selectinload(Comment.author))
        .execution_options(populate_existing=True)
    )
    row = (await session.execute(query)).first()
    if row is None:
        raise NotFoundError("Post non trovato.")
    post: Post = row[0]
    logins = {c.id: c.author.login for c in post.comments}
    out = _to_out(row, viewer_id)
    await polls.attach_votes(session, [out], viewer_id)
    detail = PostDetail.model_validate(out.model_dump())
    detail.comments = [
        comments.to_out(c, viewer_id, reply_to=logins.get(c.parent_id)) for c in post.comments
    ]
    return detail


async def create_post(session: AsyncSession, *, author: User, data: PostCreate) -> PostDetail:
    post = Post(author_id=author.id, **data.model_dump(exclude={"options", "participate"}))
    session.add(post)
    await session.flush()  # assigns post.id
    if data.post_type is PostType.POLL:
        if data.poll_mode is PollMode.OPTIONS:
            session.add_all(
                PollOption(post_id=post.id, text=text, position=position)
                for position, text in enumerate(data.options)
            )
        elif data.participate:
            session.add(PostRSVP(post_id=post.id, user_id=author.id))
    await session.commit()
    return await get_detail(session, post_id=post.id, viewer_id=author.id)


async def _owned(session: AsyncSession, post_id: UUID, user_id: UUID) -> Post:
    post = await session.get(Post, post_id)
    if post is None:
        raise NotFoundError("Post non trovato.")
    if post.author_id != user_id:
        raise ForbiddenError("Puoi modificare solo i tuoi post.")
    return post


async def update_post(
    session: AsyncSession, *, post_id: UUID, user_id: UUID, data: PostUpdate
) -> PostDetail:
    post = await _owned(session, post_id, user_id)
    changes = data.model_dump(exclude_unset=True)
    for name in ("title", "content", "category"):
        if changes.get(name) is not None:
            setattr(post, name, changes[name])
    # The kind of post never changes after creation.
    await polls.apply_capacity(session, post, changes)
    await session.commit()
    return await get_detail(session, post_id=post_id, viewer_id=user_id)


async def delete_post(session: AsyncSession, *, post_id: UUID, user_id: UUID) -> None:
    await session.delete(await _owned(session, post_id, user_id))
    await session.commit()


async def toggle_like(session: AsyncSession, *, post_id: UUID, user_id: UUID) -> LikeState:
    if await session.get(Post, post_id) is None:
        raise NotFoundError("Post non trovato.")
    like = await session.get(PostLike, (user_id, post_id))
    liked = like is None
    if like is None:
        session.add(PostLike(user_id=user_id, post_id=post_id))
    else:
        await session.delete(like)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()  # the same like arrived twice at once
    total = await session.scalar(
        select(func.count()).select_from(PostLike).where(PostLike.post_id == post_id)
    )
    return LikeState(liked=liked, like_count=int(total or 0))
