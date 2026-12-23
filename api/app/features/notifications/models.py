"""In-app notifications and the browsers subscribed to Web Push."""

from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...core.models import (
    Base,
    CreatedAtMixin,
    IdMixin,
    TimestampMixin,
    enum_type,
    post_fk,
    user_fk,
)

if TYPE_CHECKING:
    from ..users.models import User


class NotificationType(str, enum.Enum):
    POST = "post"
    COMMENT = "comment"
    REPLY = "reply"
    FOLLOW = "follow"


class Notification(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "notifications"

    recipient_id: Mapped[uuid.UUID] = user_fk()
    actor_id: Mapped[uuid.UUID] = user_fk(index=True)
    type: Mapped[NotificationType] = mapped_column(enum_type(NotificationType, "type"))
    # NULL for follows.
    post_id: Mapped[uuid.UUID | None] = post_fk(index=True)
    is_read: Mapped[bool] = mapped_column(default=False, server_default=false())

    actor: Mapped[User] = relationship("User", foreign_keys="Notification.actor_id")

    __table_args__ = (
        Index("ix_notifications_recipient_id_created_at", "recipient_id", "created_at", "id"),
        Index("ix_notifications_created_at", "created_at"),  # retention purge
    )


class PushSubscription(IdMixin, TimestampMixin, Base):
    __tablename__ = "push_subscriptions"

    user_id: Mapped[uuid.UUID] = user_fk(index=True)
    # Unique: a browser has one owner.
    endpoint: Mapped[str] = mapped_column(String(1024), unique=True)
    p256dh: Mapped[str] = mapped_column(String(128))
    auth: Mapped[str] = mapped_column(String(64))
    lang: Mapped[str] = mapped_column(String(2), default="it", server_default="it")

    __table_args__ = (CheckConstraint("lang in ('it', 'en')", name="lang_known"),)
