"""A directed follow between two students."""

from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped

from ...core.models import Base, CreatedAtMixin, user_fk


class Follow(CreatedAtMixin, Base):
    __tablename__ = "follows"

    follower_id: Mapped[uuid.UUID] = user_fk(primary_key=True)
    followee_id: Mapped[uuid.UUID] = user_fk(primary_key=True, index=True)

    __table_args__ = (CheckConstraint("follower_id <> followee_id", name="not_self"),)
