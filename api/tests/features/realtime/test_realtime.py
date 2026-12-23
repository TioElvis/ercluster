"""Fan-out, and who may open the socket."""

from __future__ import annotations

import asyncio
import json
import uuid
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.config import get_settings
from app.core.security import create_access_token
from app.features.realtime import router, service
from app.main import create_app


class Stub:
    def __init__(self, fail: bool = False, delay: float = 0) -> None:
        self.sent: list[str] = []
        self.accepted = False
        self.fail, self.delay = fail, delay

    async def accept(self) -> None:
        self.accepted = True

    async def send_text(self, data: str) -> None:
        if self.fail:
            raise RuntimeError("closed")
        await asyncio.sleep(self.delay)
        self.sent.append(data)


async def test_broadcast_drops_broken_and_stalled_clients(monkeypatch):
    monkeypatch.setattr(service, "_SEND_TIMEOUT", 0.05)
    manager = service.ConnectionManager()
    good, broken, stalled = Stub(), Stub(fail=True), Stub(delay=10)
    for socket in (good, broken, stalled):
        await manager.connect(socket, uuid.uuid4())
    await asyncio.wait_for(manager.broadcast("post.deleted", {"id": 1}), timeout=1)
    assert json.loads(good.sent[0]) == {"type": "post.deleted", "data": {"id": 1}}
    assert list(manager._active) == [good]


async def test_connection_cap_per_student():
    manager, me = service.ConnectionManager(), uuid.uuid4()
    for _ in range(service.MAX_CONNECTIONS_PER_USER):
        assert await manager.connect(Stub(), me)
    extra = Stub()
    assert not await manager.connect(extra, me) and not extra.accepted
    assert await manager.connect(Stub(), uuid.uuid4())


def _connect(headers: dict) -> None:
    with TestClient(create_app()).websocket_connect("/ws", headers=headers):
        pass


@pytest.fixture
def session_cookie(monkeypatch):
    """A valid session for a student the (stubbed) database knows."""

    async def get_by_id(session, user_id):
        return SimpleNamespace(token_version=0)

    class NoSession:
        async def __aenter__(self):
            return None

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(router.users, "get_by_id", get_by_id)
    monkeypatch.setattr(router, "get_sessionmaker", lambda: NoSession)
    token = create_access_token(get_settings(), user_id=uuid.uuid4(), login="a")
    return f"access_token={token}"


def test_session_and_origin_are_required(session_cookie):
    _connect({"cookie": session_cookie, "origin": "http://localhost:3000"})
    for headers in ({}, {"cookie": "access_token=junk"},
                    {"cookie": session_cookie, "origin": "https://evil.example"}):
        with pytest.raises(WebSocketDisconnect):
            _connect(headers)
