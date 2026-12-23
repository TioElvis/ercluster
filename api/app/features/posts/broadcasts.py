"""Live events of the board. They reach everyone, so they never carry one
viewer's flags (``is_mine``, ``liked_by_me``...): each client works those out."""

from __future__ import annotations

from uuid import UUID

from ..realtime.service import manager
from .schemas import CommentOut, PollState, PostDetail, RsvpState


def _neutral(comment: CommentOut) -> CommentOut:
    return comment.model_copy(update={"is_mine": False})


def _public(post: PostDetail) -> dict:
    public = post.model_copy(
        update={
            "is_mine": False,
            "liked_by_me": False,
            "joined_by_me": False,
            "poll_options": [
                o.model_copy(update={"voted_by_me": False}) for o in post.poll_options
            ],
            "comments": [_neutral(c) for c in post.comments],
        }
    )
    return public.model_dump(mode="json")


async def post_created(post: PostDetail) -> None:
    await manager.broadcast("post.created", _public(post))


async def post_updated(post: PostDetail) -> None:
    await manager.broadcast("post.updated", _public(post))


async def post_deleted(post_id: UUID) -> None:
    await manager.broadcast("post.deleted", {"id": post_id})


async def post_liked(post_id: UUID, like_count: int) -> None:
    await manager.broadcast("post.like", {"post_id": post_id, "like_count": like_count})


async def comment_created(post_id: UUID, comment_count: int, comment: CommentOut) -> None:
    await manager.broadcast(
        "comment.created",
        {
            "post_id": post_id,
            "comment_count": comment_count,
            "comment": _neutral(comment).model_dump(mode="json"),
        },
    )


async def comment_deleted(post_id: UUID, comment_id: UUID, comment_count: int) -> None:
    await manager.broadcast(
        "comment.deleted",
        {"post_id": post_id, "comment_id": comment_id, "comment_count": comment_count},
    )


async def rsvp_changed(post_id: UUID, state: RsvpState) -> None:
    await manager.broadcast(
        "post.rsvp",
        {"post_id": post_id, "rsvp_count": state.rsvp_count, "rsvp_full": state.rsvp_full},
    )


async def poll_voted(state: PollState) -> None:
    options = [{"id": o.id, "vote_count": o.vote_count} for o in state.options]
    await manager.broadcast("post.poll_vote", {"post_id": state.post_id, "options": options})
