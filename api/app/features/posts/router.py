"""Board posts and likes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status

from ...core.deps import SessionDep
from ..auth.deps import CurrentUser, LimitPosts, LimitWrites
from ..notifications import push
from ..notifications import service as notifications
from . import broadcasts, service
from .models import PostCategory, PostType
from .schemas import LikeState, PostCreate, PostDetail, PostPage, PostUpdate

router = APIRouter(prefix="/posts", tags=["posts"])


@router.get("", response_model=PostPage)
async def list_posts(
    session: SessionDep,
    user: CurrentUser,
    category: list[PostCategory] | None = Query(default=None),  # repeatable
    post_type: PostType | None = Query(default=None),
    q: str | None = Query(default=None, max_length=64),
    cursor: UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PostPage:
    return await service.list_posts(
        session,
        viewer_id=user.id,
        categories=category,
        post_type=post_type,
        q=q,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "",
    response_model=PostDetail,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(LimitPosts)],
)
async def create_post(
    session: SessionDep, user: CurrentUser, data: PostCreate, background: BackgroundTasks
) -> PostDetail:
    post = await service.create_post(session, author=user, data=data)
    await broadcasts.post_created(post)
    ids = await notifications.post_published(session, post.id, user.id)
    background.add_task(push.deliver, ids)
    return post


@router.get("/{post_id}", response_model=PostDetail)
async def get_post(session: SessionDep, user: CurrentUser, post_id: UUID) -> PostDetail:
    return await service.get_detail(session, post_id=post_id, viewer_id=user.id)


@router.patch("/{post_id}", response_model=PostDetail, dependencies=[Depends(LimitWrites)])
async def update_post(
    session: SessionDep, user: CurrentUser, post_id: UUID, data: PostUpdate
) -> PostDetail:
    post = await service.update_post(session, post_id=post_id, user_id=user.id, data=data)
    await broadcasts.post_updated(post)
    return post


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(session: SessionDep, user: CurrentUser, post_id: UUID) -> None:
    await service.delete_post(session, post_id=post_id, user_id=user.id)
    await broadcasts.post_deleted(post_id)


@router.post("/{post_id}/like", response_model=LikeState, dependencies=[Depends(LimitWrites)])
async def toggle_like(session: SessionDep, user: CurrentUser, post_id: UUID) -> LikeState:
    state = await service.toggle_like(session, post_id=post_id, user_id=user.id)
    await broadcasts.post_liked(post_id, state.like_count)
    return state
