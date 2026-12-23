"""The student account. No roles: authorization is by ownership."""

from __future__ import annotations

from datetime import datetime
import enum

from sqlalchemy import DateTime, Index, String, Text, true
from sqlalchemy.orm import Mapped, mapped_column

from ...core.models import Base, IdMixin, TimestampMixin, enum_type, trigram_index_args


class PostNotify(str, enum.Enum):
    OFF = "off"
    FOLLOWED = "followed"  # only posts from people they follow
    ALL = "all"


class User(IdMixin, TimestampMixin, Base):
    __tablename__ = "users"

    # The 42 login is the only link to the Intra. No email, 42 id or photo.
    login: Mapped[str] = mapped_column(String(64), unique=True)
    display_name: Mapped[str | None] = mapped_column(String(128))
    funny_avatar_url: Mapped[str | None] = mapped_column(String(512))
    campus: Mapped[str | None] = mapped_column(String(128))

    notify_posts: Mapped[PostNotify] = mapped_column(
        enum_type(PostNotify, "notify_posts"),
        default=PostNotify.FOLLOWED,
        server_default=PostNotify.FOLLOWED.value,
    )
    notify_comments: Mapped[bool] = mapped_column(default=True, server_default=true())
    notify_follows: Mapped[bool] = mapped_column(default=True, server_default=true())

    # 42 user tokens, encrypted at rest.
    intra_access_token_enc: Mapped[str | None] = mapped_column(Text)
    intra_refresh_token_enc: Mapped[str | None] = mapped_column(Text)
    intra_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Bumped on logout: older session tokens stop working.
    token_version: Mapped[int] = mapped_column(default=0, server_default="0")

    __table_args__ = (
        Index("ix_users_login_trgm", "login", **trigram_index_args("login")),
        Index(
            "ix_users_display_name_trgm", "display_name", **trigram_index_args("display_name")
        ),
    )

    @property
    def avatar_url(self) -> str | None:
        """The picture shown to everyone (None until a funny one is picked)."""
        return self.funny_avatar_url

    @property
    def has_funny_avatar(self) -> bool:
        return self.funny_avatar_url is not None


