"""The logged-in student's own account."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...core.deps import SessionDep
from ..auth.deps import CurrentUser, LimitWrites
from . import service
from .schemas import AvatarRegenerate, UserMe

router = APIRouter(tags=["me"])


@router.get("/me", response_model=UserMe)
async def read_me(user: CurrentUser) -> UserMe:
    return UserMe.model_validate(user)


@router.post("/me/avatar", response_model=UserMe, dependencies=[Depends(LimitWrites)])
async def regenerate_avatar(
    body: AvatarRegenerate, session: SessionDep, user: CurrentUser
) -> UserMe:
    return UserMe.model_validate(await service.set_funny_avatar(session, user, body.style))


@router.delete("/me/avatar", response_model=UserMe, dependencies=[Depends(LimitWrites)])
async def reset_avatar(session: SessionDep, user: CurrentUser) -> UserMe:
    return UserMe.model_validate(await service.set_funny_avatar(session, user, None))
