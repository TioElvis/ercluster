"""Student search and directory."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from ...core.deps import SessionDep, SettingsDep, per_app
from ...integrations.intra42.users import IntraUsers
from ..auth.deps import CurrentUser, LimitSearch
from ..users import service as users
from ..users.schemas import UserPublic
from . import service
from .schemas import StudentPage, StudentPreviewItem

router = APIRouter(prefix="/students", tags=["students"], dependencies=[Depends(LimitSearch)])

Query64 = Annotated[str, Query(max_length=64)]


def _private_cache(response: Response, seconds: int) -> None:
    response.headers["Cache-Control"] = f"private, max-age={seconds}"


@router.get("", response_model=list[UserPublic])
async def search_students(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    response: Response,
    q: Query64 = "",
    limit: int = Query(20, ge=1, le=50),
) -> list[UserPublic]:
    _private_cache(response, settings.http_cache_seconds)
    return [UserPublic.model_validate(u) for u in await users.search(session, q, limit)]


@router.get("/page", response_model=StudentPage)
async def students_page(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    response: Response,
    q: Query64 = "",
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(20, ge=1, le=50),
) -> StudentPage:
    _private_cache(response, settings.http_cache_seconds)
    found, total, page, pages = await users.directory_page(session, q, page, page_size)
    return StudentPage(
        items=[UserPublic.model_validate(u) for u in found],
        total=total,
        page=page,
        pages=pages,
    )


@router.get("/preview", response_model=list[StudentPreviewItem])
async def students_preview(
    session: SessionDep,
    user: CurrentUser,
    response: Response,
    intra: IntraUsers = Depends(per_app(IntraUsers)),
    q: Query64 = "",
) -> list[StudentPreviewItem]:
    _private_cache(response, 30)
    return await service.preview(session, intra, q)
