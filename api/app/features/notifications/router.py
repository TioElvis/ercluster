"""Notifications, their settings, and browser push."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from ...core.deps import SessionDep, SettingsDep
from ..auth.deps import CurrentUser, LimitPush
from ..users import service as users
from . import push, service
from .models import NotificationType
from .schemas import (
    NotificationPage,
    NotificationSettings,
    NotificationSettingsUpdate,
    PushKey,
    PushSubscriptionIn,
    PushUnsubscribeIn,
    UnreadCount,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])

# The tabs of the UI and the kinds each one shows (none: everything).
_TABS: dict[str, tuple[NotificationType, ...]] = {
    "all": (),
    "posts": (NotificationType.POST,),
    "comments": (NotificationType.COMMENT, NotificationType.REPLY),
    "follows": (NotificationType.FOLLOW,),
}


@router.get("", response_model=NotificationPage)
async def list_notifications(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    cursor: UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    tab: Literal["all", "posts", "comments", "follows"] = Query(default="all", alias="filter"),
) -> NotificationPage:
    return await service.list_page(
        session, settings, user.id, kinds=_TABS[tab], cursor=cursor, limit=limit
    )


@router.get("/unread-count", response_model=UnreadCount)
async def unread_count(
    session: SessionDep, user: CurrentUser, settings: SettingsDep, response: Response
) -> UnreadCount:
    response.headers["Cache-Control"] = "no-store"
    return UnreadCount(unread=await service.unread_count(session, settings, user.id))


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all(session: SessionDep, user: CurrentUser) -> None:
    await service.mark_all_read(session, user.id)


@router.get("/settings", response_model=NotificationSettings)
async def read_settings(user: CurrentUser) -> NotificationSettings:
    return NotificationSettings.model_validate(user)


@router.patch("/settings", response_model=NotificationSettings)
async def update_settings(
    session: SessionDep, user: CurrentUser, data: NotificationSettingsUpdate
) -> NotificationSettings:
    updated = await users.set_notification_preferences(
        session, user.id, data.model_dump(exclude_unset=True)
    )
    return NotificationSettings.model_validate(updated)


@router.get("/push/key", response_model=PushKey)
async def push_key(user: CurrentUser, settings: SettingsDep) -> PushKey:
    return PushKey(public_key=settings.vapid_public_key if settings.push_configured else None)


@router.post(
    "/push/subscribe",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(LimitPush)],
)
async def push_subscribe(
    session: SessionDep, user: CurrentUser, data: PushSubscriptionIn
) -> None:
    await push.subscribe(session, user.id, data)


@router.post("/push/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
async def push_unsubscribe(
    session: SessionDep, user: CurrentUser, data: PushUnsubscribeIn
) -> None:
    await push.unsubscribe(session, user.id, data.endpoint)
