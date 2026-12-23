"""Web Push: the browsers of each student, and delivery to them."""

from __future__ import annotations

import asyncio
import json
import logging
from uuid import UUID

from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.config import Settings, get_settings
from ...core.database import get_sessionmaker
from .models import Notification, NotificationType, PushSubscription
from .schemas import PushSubscriptionIn

logger = logging.getLogger("app.push")

MAX_SUBSCRIPTIONS_PER_USER = 10  # the oldest browsers are dropped beyond this
_TTL_SECONDS = 24 * 3600  # how long a push service keeps a message
_TIMEOUT_SECONDS = 10
_CONCURRENCY = 10
_GONE = {404, 410}  # the subscription no longer exists

_TITLE = "ercluster"
_TEXT: dict[str, dict[NotificationType, str]] = {
    "it": {
        NotificationType.POST: "{actor} ha pubblicato un post",
        NotificationType.COMMENT: "{actor} ha commentato un tuo post",
        NotificationType.REPLY: "{actor} ha risposto a un tuo commento",
        NotificationType.FOLLOW: "{actor} ha iniziato a seguirti",
    },
    "en": {
        NotificationType.POST: "{actor} published a post",
        NotificationType.COMMENT: "{actor} commented on your post",
        NotificationType.REPLY: "{actor} replied to your comment",
        NotificationType.FOLLOW: "{actor} started following you",
    },
}


async def _save(session: AsyncSession, user_id: UUID, data: PushSubscriptionIn) -> UUID:
    row = await session.scalar(
        select(PushSubscription).where(PushSubscription.endpoint == data.endpoint)
    )
    if row is None:
        row = PushSubscription(endpoint=data.endpoint)
        session.add(row)
    row.user_id = user_id  # a browser belongs to whoever is logged in on it
    row.p256dh = data.keys.p256dh
    row.auth = data.keys.auth
    row.lang = data.lang
    await session.flush()
    return row.id


async def subscribe(session: AsyncSession, user_id: UUID, data: PushSubscriptionIn) -> None:
    try:
        saved = await _save(session, user_id, data)
    except IntegrityError:  # the same browser subscribed twice at once
        await session.rollback()
        saved = await _save(session, user_id, data)
    stale = list(
        await session.scalars(
            select(PushSubscription.id)
            .where(PushSubscription.user_id == user_id, PushSubscription.id != saved)
            .order_by(PushSubscription.created_at.desc(), PushSubscription.id.desc())
            .offset(MAX_SUBSCRIPTIONS_PER_USER - 1)
        )
    )
    if stale:
        await session.execute(delete(PushSubscription).where(PushSubscription.id.in_(stale)))
    await session.commit()


async def unsubscribe(session: AsyncSession, user_id: UUID, endpoint: str) -> None:
    """Forget one of the caller's browsers (a no-op for anyone else's)."""
    await session.execute(
        delete(PushSubscription).where(
            PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint
        )
    )
    await session.commit()


def _payload(notification: Notification, lang: str) -> str:
    login = notification.actor.login
    if notification.type is NotificationType.FOLLOW:
        url = f"/u/{login}"
    elif notification.post_id is not None:
        url = f"/post/{notification.post_id}"
    else:
        url = "/"
    text = _TEXT.get(lang, _TEXT["it"])[notification.type]
    return json.dumps(
        {
            "title": _TITLE,
            "body": text.format(actor=f"@{login}"),
            "url": url,
            "tag": f"notification-{notification.id}",
        }
    )


def _send(settings: Settings, subscription: dict, payload: str) -> None:
    """Blocking send of one message (run it in a thread)."""
    webpush(
        subscription_info=subscription,
        data=payload,
        vapid_private_key=settings.vapid_private_key,
        # A fresh dict each time: pywebpush writes the audience into it.
        vapid_claims={"sub": settings.vapid_subject},
        ttl=_TTL_SECONDS,
        timeout=_TIMEOUT_SECONDS,
    )


async def deliver(notification_ids: list[UUID]) -> None:
    """Push notifications to their recipients' browsers.

    Runs after the response, so it opens its own sessions and never raises.
    """
    settings = get_settings()
    if not settings.push_configured or not notification_ids:
        return
    try:
        maker = get_sessionmaker()
        async with maker() as session:
            rows = await session.execute(
                select(Notification, PushSubscription)
                .join(PushSubscription, PushSubscription.user_id == Notification.recipient_id)
                .options(selectinload(Notification.actor))
                .where(Notification.id.in_(notification_ids))
            )
            jobs = [
                (
                    sub.id,
                    {"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                    _payload(notification, sub.lang),
                )
                for notification, sub in rows.all()
            ]

        limit = asyncio.Semaphore(_CONCURRENCY)

        async def one(sub_id: UUID, subscription: dict, payload: str) -> UUID | None:
            """The id of a subscription to delete, if it is gone."""
            async with limit:
                try:
                    await asyncio.to_thread(_send, settings, subscription, payload)
                except WebPushException as exc:
                    code = getattr(exc.response, "status_code", None)
                    if code in _GONE:
                        return sub_id
                    # No message: it can contain the endpoint.
                    logger.warning("Push rejected (subscription %s, status %s)", sub_id, code)
                except Exception as exc:  # noqa: BLE001 - one bad send must not stop the rest
                    logger.warning(
                        "Push failed (subscription %s, %s)", sub_id, type(exc).__name__
                    )
            return None

        gone = [i for i in await asyncio.gather(*(one(*job) for job in jobs)) if i]
        if gone:
            async with maker() as session:
                await session.execute(
                    delete(PushSubscription).where(PushSubscription.id.in_(gone))
                )
                await session.commit()
    except Exception:  # noqa: BLE001 - background task: log and move on
        logger.exception("Push delivery failed")
