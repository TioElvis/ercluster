"""``GET /ws``: the server pushes events; anything received is ignored.

Authenticated by the session cookie, with an Origin check against cross-site
WebSocket hijacking.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ...core.config import get_settings
from ...core.database import get_sessionmaker
from ...core.security import TokenError, decode_claims
from ..users import service as users
from .service import manager

logger = logging.getLogger("app.ws")

router = APIRouter()

_POLICY_VIOLATION = 1008  # RFC 6455


async def _authenticate(websocket: WebSocket):
    """The student's id, or None (deny by default)."""
    settings = get_settings()
    origin = websocket.headers.get("origin")
    if origin is not None and origin not in settings.cors_origins:
        return None
    token = websocket.cookies.get(settings.cookie_name)
    if not token:
        return None
    try:
        user_id, version = decode_claims(settings, token)
    except TokenError:
        return None
    async with get_sessionmaker()() as session:
        user = await users.get_by_id(session, user_id)
    if user is None or user.token_version != version:
        return None
    return user_id


@router.websocket("/ws")
async def ws_endpoint(websocket: WebSocket) -> None:
    user_id = await _authenticate(websocket)
    if user_id is None or not await manager.connect(websocket, user_id):
        await websocket.close(code=_POLICY_VIOLATION)
        return
    try:
        while True:
            await websocket.receive_text()  # returns when the client goes away
    except WebSocketDisconnect:
        pass
    except Exception:  # noqa: BLE001 - clean up on any transport error
        logger.debug("WebSocket closed with error", exc_info=True)
    finally:
        manager.disconnect(websocket)
