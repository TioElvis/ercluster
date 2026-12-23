from __future__ import annotations

import json

import pytest

from app.core.config import get_settings
from app.features.notifications import push, service

ENDPOINT = "https://fcm.googleapis.com/fcm/send/abc123"


@pytest.fixture(autouse=True)
def _purge_due(monkeypatch):
    monkeypatch.setattr(service, "_last_purge", -1e9)


@pytest.fixture
def push_on(monkeypatch):
    """Configure VAPID and record what would be sent."""
    settings = get_settings()
    monkeypatch.setattr(settings, "vapid_public_key", "public")
    monkeypatch.setattr(settings, "vapid_private_key", "private")
    monkeypatch.setattr(settings, "vapid_subject", "mailto:test@example.org")
    sent: list[tuple[str, dict]] = []

    def _record(_settings, subscription, payload):
        sent.append((subscription["endpoint"], json.loads(payload)))

    monkeypatch.setattr(push, "_send", _record)
    return sent


@pytest.fixture
def subscribe(client):
    async def _subscribe(endpoint: str = ENDPOINT, lang: str = "it"):
        keys = {"p256dh": "B" * 87, "auth": "a" * 22}
        return await client.post(
            "/notifications/push/subscribe",
            json={"endpoint": endpoint, "keys": keys, "lang": lang},
        )

    return _subscribe
