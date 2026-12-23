"""Follow and unfollow a student."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from ...core.deps import SessionDep
from ..auth.deps import CurrentUser, LimitWrites
from . import service

router = APIRouter(prefix="/users", tags=["follows"])

Login = Annotated[str, Path(min_length=1, max_length=64)]


@router.post(
    "/{login}/follow",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(LimitWrites)],
)
async def follow(session: SessionDep, user: CurrentUser, login: Login) -> None:
    await service.follow(session, user.id, login)


@router.delete(
    "/{login}/follow",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(LimitWrites)],
)
async def unfollow(session: SessionDep, user: CurrentUser, login: Login) -> None:
    await service.unfollow(session, user.id, login)
