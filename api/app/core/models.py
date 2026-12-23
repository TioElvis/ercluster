"""Declarative base and shared column helpers."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Predictable constraint names, so later migrations can alter or drop them.
_NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared declarative base for every ORM model."""

    metadata = MetaData(naming_convention=_NAMING)


def new_id() -> uuid.UUID:
    """A random UUID. Ids carry no order: lists are sorted and paginated by
    ``created_at`` (then id as tie-break), never by id."""
    return uuid.uuid4()


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)


class CreatedAtMixin:
    """``created_at`` from the database clock (UTC)."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class TimestampMixin(CreatedAtMixin):
    """For rows that can be edited."""

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def enum_type(values: type[enum.Enum], name: str) -> Enum:
    """A VARCHAR holding the enum **values**, checked by the database."""
    return Enum(
        values,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda members: [m.value for m in members],
    )


def user_fk(**kwargs) -> Mapped[uuid.UUID]:
    """A column owned by a user: the row goes away with the account."""
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), **kwargs)


def post_fk(**kwargs) -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), **kwargs)


def trigram_index_args(column: str) -> dict:
    """Keyword arguments of a Postgres trigram index, for ``ILIKE '%q%'``."""
    return {"postgresql_using": "gin", "postgresql_ops": {column: "gin_trgm_ops"}}
