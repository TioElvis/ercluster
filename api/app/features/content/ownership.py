"""Who added each file. Only that student may replace or delete it."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ContentUpload


async def owned_paths(session: AsyncSession, user_id: UUID, section: str) -> set[str]:
    query = select(ContentUpload.path).where(
        ContentUpload.user_id == user_id, ContentUpload.section == section
    )
    return set(await session.scalars(query))


async def record(session: AsyncSession, user_id: UUID, section: str, path: str) -> None:
    """Remember the uploader. Another student's row is only reached here when the
    file had vanished from the repository, so it is reassigned."""
    row = await session.get(ContentUpload, (section, path))
    if row is None:
        session.add(ContentUpload(section=section, path=path, user_id=user_id))
    else:
        row.user_id = user_id
    await session.commit()


async def forget(session: AsyncSession, section: str, paths: list[str]) -> None:
    await session.execute(
        delete(ContentUpload).where(
            ContentUpload.section == section, ContentUpload.path.in_(paths)
        )
    )
    await session.commit()
