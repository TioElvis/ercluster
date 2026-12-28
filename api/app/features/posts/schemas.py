"""Post and comment DTOs with bounded input."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..users.schemas import UserPublic
from .models import PollMode, PostCategory, PostType

TITLE_MAX = 140
CONTENT_MAX = 4000
COMMENT_MAX = 2000
TEAM_MAX = 3  # seats of a "cerco team" attendance poll
PARTICIPANTS_MAX = 500
OPTIONS_MIN = 2
OPTIONS_MAX = 10
OPTION_MAX_LEN = 120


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
    post_type: PostType = PostType.POST
    # Attendance polls only; None = unlimited.
    max_participants: int | None = Field(default=None, ge=1, le=PARTICIPANTS_MAX)
    poll_mode: PollMode = PollMode.ATTENDANCE
    poll_multi: bool = False  # options polls only
    poll_public: bool | None = False  # everyone sees the names, not only the author
    options: list[str] = Field(default_factory=list, max_length=50)
    participate: bool = True  # the author joins their own attendance poll

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _required(v, "Il titolo è obbligatorio.")

    @field_validator("content")
    @classmethod
    def _content(cls, v: str) -> str:
        return v.strip()

    @model_validator(mode="after")
    def _poll_fields(self) -> "PostCreate":
        """Drop what doesn't apply to the kind of post, then check the rest."""
        self.poll_public = bool(self.poll_public)  # new polls are never NULL
        is_options = self.post_type is PostType.POLL and self.poll_mode is PollMode.OPTIONS
        if self.post_type is PostType.POST:
            self.poll_mode = PollMode.ATTENDANCE
            self.poll_public = None
        if self.post_type is PostType.POST or is_options:
            self.max_participants = None
        if not is_options:
            self.options, self.poll_multi = [], False
        else:
            unique: dict[str, str] = {}
            for raw in self.options:
                if text := raw.strip()[:OPTION_MAX_LEN].strip():
                    unique.setdefault(text.casefold(), text)
            if len(unique) < OPTIONS_MIN:
                raise ValueError(f"Servono almeno {OPTIONS_MIN} opzioni diverse.")
            self.options = list(unique.values())[:OPTIONS_MAX]
        if (
            self.post_type is PostType.POLL
            and not is_options
            and self.category is PostCategory.CERCO_TEAM
            and not (self.max_participants and self.max_participants <= TEAM_MAX)
        ):
            raise ValueError(f"'Cerco team' vuole da 1 a {TEAM_MAX} partecipanti.")
        return self


class PostUpdate(BaseModel):
    """Only the fields sent change. The title can't be blanked; an empty
    ``content`` clears the description."""

    title: str | None = Field(default=None, max_length=TITLE_MAX)
    content: str | None = Field(default=None, max_length=CONTENT_MAX)
    category: PostCategory | None = None
    # Sending null means unlimited; omitting it keeps the current value.
    max_participants: int | None = Field(default=None, ge=1, le=PARTICIPANTS_MAX)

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


class PollOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    vote_count: int = 0
    voted_by_me: bool = False


class PollState(BaseModel):
    post_id: UUID
    options: list[PollOptionOut]


class PollVoteIn(BaseModel):
    option_id: UUID


class RsvpState(BaseModel):
    joined: bool
    rsvp_count: int
    rsvp_full: bool


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None
    content: str
    category: PostCategory
    post_type: PostType
    max_participants: int | None = None
    poll_mode: PollMode = PollMode.ATTENDANCE
    poll_multi: bool = False
    poll_public: bool | None = None
    poll_options: list[PollOptionOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    author: UserPublic
    like_count: int = 0
    comment_count: int = 0
    liked_by_me: bool = False
    is_mine: bool = False
    rsvp_count: int = 0
    rsvp_full: bool = False
    joined_by_me: bool = False


class PostDetail(PostOut):
    comments: list[CommentOut] = Field(default_factory=list)


class PostPage(BaseModel):
    items: list[PostOut]
    next_cursor: UUID | None = None


class LikeState(BaseModel):
    liked: bool
    like_count: int
