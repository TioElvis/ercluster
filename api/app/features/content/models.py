"""Who added each file: only that student may replace or delete it."""

from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from ...core.models import Base, TimestampMixin, user_fk


class ContentUpload(TimestampMixin, Base):
    __tablename__ = "content_uploads"

    section: Mapped[str] = mapped_column(String(16), primary_key=True)
    path: Mapped[str] = mapped_column(String(512), primary_key=True)
    user_id: Mapped[uuid.UUID] = user_fk(index=True)

    __table_args__ = (
        CheckConstraint("section in ('material', 'archive')", name="section_known"),
    )
