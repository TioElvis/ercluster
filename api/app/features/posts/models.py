"""Board messages, comments, likes, attendance and polls."""

from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...core.models import (
    Base,
    CreatedAtMixin,
    IdMixin,
    TimestampMixin,
    enum_type,
    post_fk,
    trigram_index_args,
    user_fk,
)

if TYPE_CHECKING:
    from ..users.models import User


class PostCategory(str, enum.Enum):
    STUDIO = "studio"
    CERCO_TEAM = "cerco_team"
    EVENTO_CASUALE = "evento_casuale"
    MERCATINO = "mercatino"
    OFF_TOPIC = "off_topic"


class PostType(str, enum.Enum):
    POST = "post"
    POLL = "poll"  # "sondaggio" in the UI


class PollMode(str, enum.Enum):
    ATTENDANCE = "attendance"  # one "Ci sto!" button
    OPTIONS = "options"  # custom options, single or multiple choice


class Post(IdMixin, TimestampMixin, Base):
    __tablename__ = "posts"

    author_id: Mapped[uuid.UUID] = user_fk()
    title: Mapped[str | None] = mapped_column(String(140))
    content: Mapped[str] = mapped_column(Text)
    category: Mapped[PostCategory] = mapped_column(enum_type(PostCategory, "category"))
    post_type: Mapped[PostType] = mapped_column(
        enum_type(PostType, "post_type"),
        default=PostType.POST,
        server_default=PostType.POST.value,
    )
    # NULL = unlimited. Only meaningful for polls.
    max_participants: Mapped[int | None]
    poll_mode: Mapped[PollMode] = mapped_column(
        enum_type(PollMode, "poll_mode"),
        default=PollMode.ATTENDANCE,
        server_default=PollMode.ATTENDANCE.value,
    )
    poll_multi: Mapped[bool] = mapped_column(default=False, server_default=false())
    # Who sees the names behind a poll: everyone (True) or the author (False).
    # NULL = polls older than the choice: options anonymous, attendance visible.
    poll_public: Mapped[bool | None]

    author: Mapped[User] = relationship("User")
    comments: Mapped[list[Comment]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Comment.created_at",
    )
    likes: Mapped[list[PostLike]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )
    rsvps: Mapped[list[PostRSVP]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )
    poll_options: Mapped[list[PollOption]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PollOption.position",
    )

    __table_args__ = (
        CheckConstraint("max_participants > 0", name="max_participants_positive"),
        # The feed is read newest first, whole or filtered by category.
        Index("ix_posts_created_at_id", "created_at", "id"),
        Index("ix_posts_category_created_at", "category", "created_at"),
        Index("ix_posts_author_id", "author_id"),
        Index("ix_posts_title_trgm", "title", **trigram_index_args("title")),
        Index("ix_posts_content_trgm", "content", **trigram_index_args("content")),
    )


class Comment(IdMixin, TimestampMixin, Base):
    __tablename__ = "comments"

    post_id: Mapped[uuid.UUID] = post_fk()
    author_id: Mapped[uuid.UUID] = user_fk(index=True)
    # A reply points at the comment it answers; deleting that one keeps replies.
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("comments.id", ondelete="SET NULL"), index=True
    )
    content: Mapped[str] = mapped_column(Text)

    post: Mapped[Post] = relationship(back_populates="comments")
    author: Mapped[User] = relationship("User")

    __table_args__ = (
        Index("ix_comments_post_id_created_at", "post_id", "created_at"),
        Index("ix_comments_content_trgm", "content", **trigram_index_args("content")),
    )


class PostLike(CreatedAtMixin, Base):
    """One per student and post: the primary key makes it idempotent."""

    __tablename__ = "post_likes"

    user_id: Mapped[uuid.UUID] = user_fk(primary_key=True)
    post_id: Mapped[uuid.UUID] = post_fk(primary_key=True, index=True)


class PostRSVP(CreatedAtMixin, Base):
    """A student attending a poll (separate from likes on purpose)."""

    __tablename__ = "post_rsvps"

    user_id: Mapped[uuid.UUID] = user_fk(primary_key=True)
    post_id: Mapped[uuid.UUID] = post_fk(primary_key=True, index=True)

    user: Mapped[User] = relationship("User")


class PollOption(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "poll_options"

    post_id: Mapped[uuid.UUID] = post_fk()
    text: Mapped[str] = mapped_column(String(120))
    position: Mapped[int] = mapped_column(default=0, server_default="0")

    post: Mapped[Post] = relationship(back_populates="poll_options")
    votes: Mapped[list[PollVote]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (UniqueConstraint("post_id", "position"),)


class PollVote(CreatedAtMixin, Base):
    """Single versus multiple choice is enforced by the service."""

    __tablename__ = "poll_votes"

    option_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("poll_options.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = user_fk(primary_key=True, index=True)
