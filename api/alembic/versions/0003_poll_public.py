"""choose who sees the names behind a poll

Revision ID: 0003_poll_public
Revises: 0002_stats_cache
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_poll_public"
down_revision: str | None = "0002_stats_cache"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # No default: NULL marks the polls created before the choice existed.
    op.add_column("posts", sa.Column("poll_public", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("posts", "poll_public")
