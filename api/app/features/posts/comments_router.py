"""Comment on a post, delete your own comment."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ...core.deps import SessionDep
from ..auth.deps import CurrentUser, LimitComments
from . import broadcasts, comments
from .schemas import CommentCreate, CommentOut

router = APIRouter(tags=["comments"])


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(LimitComments)],
)
async def add_comment(
    session: SessionDep, user: CurrentUser, post_id: UUID, data: CommentCreate
) -> CommentOut:
    comment = await comments.add(session, post_id=post_id, author=user, data=data)
    total = await comments.count(session, post_id)
    await broadcasts.comment_created(post_id, total, comment)
    return comment


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(session: SessionDep, user: CurrentUser, comment_id: UUID) -> None:
    post_id = await comments.delete(session, comment_id=comment_id, user_id=user.id)
    total = await comments.count(session, post_id)
    await broadcasts.comment_deleted(post_id, comment_id, total)
