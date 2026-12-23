"""Post and comment DTOs with bounded input."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..users.schemas import UserPublic
from .models import PostCategory, PostType

TITLE_MAX = 140
CONTENT_MAX = 4000
COMMENT_MAX = 2000


def _required(value: str | None, message: str) -> str:
    """Trim; reject None and blank strings."""
    value = (value or "").strip()
    if not value:
        raise ValueError(message)
    return value


class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    content: str = Field(default="", max_length=CONTENT_MAX)  # optional description
    category: PostCategory

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _required(v, "Il titolo è obbligatorio.")

    @field_validator("content")
    @classmethod
    def _content(cls, v: str) -> str:
        return v.strip()


class PostUpdate(BaseModel):
    """Only the fields sent change. The title can't be blanked; an empty
    ``content`` clears the description."""

    title: str | None = Field(default=None, max_length=TITLE_MAX)
    content: str | None = Field(default=None, max_length=CONTENT_MAX)
    category: PostCategory | None = None

    @field_validator("title")
    @classmethod
    def _title(cls, v: str | None) -> str:
        # Runs only when sent, so an explicit null is rejected too.
        return _required(v, "Il titolo è obbligatorio.")

    @field_validator("content")
    @classmethod
    def _content(cls, v: str | None) -> str | None:
        return None if v is None else v.strip()


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=COMMENT_MAX)
    parent_id: UUID | None = None  # answering another comment of the same post

    @field_validator("content")
    @classmethod
    def _content(cls, v: str) -> str:
        return _required(v, "Il commento è vuoto.")


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    content: str
    created_at: datetime
    author: UserPublic
    is_mine: bool = False
    parent_id: UUID | None = None
    # Login to @ref; None once the answered comment has been deleted.
    reply_to: str | None = None


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None
    content: str
    category: PostCategory
    post_type: PostType
    created_at: datetime
    updated_at: datetime
    author: UserPublic
    like_count: int = 0
    comment_count: int = 0
    liked_by_me: bool = False
    is_mine: bool = False


class PostDetail(PostOut):
    comments: list[CommentOut] = Field(default_factory=list)


class PostPage(BaseModel):
    items: list[PostOut]
    next_cursor: UUID | None = None


class LikeState(BaseModel):
    liked: bool
    like_count: int
