"""Local mirror of a student's sign-up to an official 42 event."""

from __future__ import annotations

import uuid

from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from ...core.models import Base, CreatedAtMixin, user_fk


class EventInterest(CreatedAtMixin, Base):
    __tablename__ = "event_interests"

    user_id: Mapped[uuid.UUID] = user_fk(primary_key=True)
    # The 42 event id: events live on the Intra, so there is no foreign key.
    event_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=False, index=True
    )
    # The registration id on 42, needed to cancel it.
    intra_events_user_id: Mapped[int | None] = mapped_column(BigInteger)
