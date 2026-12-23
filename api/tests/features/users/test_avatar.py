"""Funny pictures: random, anonymous, kept across logins."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest

from app.core.database import get_sessionmaker
from app.features.users import service
from app.features.users.avatars import funny_avatar_url
from app.features.users.schemas import AvatarStyle
from app.integrations.intra42.types import Me
from app.registry import User


@pytest.mark.parametrize("style", list(AvatarStyle))
def test_url_is_random_short_and_anonymous(style):
    first = funny_avatar_url(style)
    assert first != funny_avatar_url(style)
    assert len(first) <= 512
    assert urlsplit(first).hostname == "api.dicebear.com"


def test_styles_differ():
    male = parse_qs(urlsplit(funny_avatar_url(AvatarStyle.MALE)).query)
    female = parse_qs(urlsplit(funny_avatar_url(AvatarStyle.FEMALE)).query)
    assert male["top"] != female["top"]
    assert female["facialHairProbability"] == ["0"]


async def test_regenerate_and_reset(client, users):
    changed = (await client.post("/me/avatar", json={"style": "female"})).json()
    assert "/avataaars/" in changed["avatar_url"] and changed["has_funny_avatar"]
    async with get_sessionmaker()() as session:
        assert (await session.get(User, users["bob"].id)).avatar_url is None

    reset = (await client.delete("/me/avatar")).json()
    assert reset["avatar_url"] is None and not reset["has_funny_avatar"]


async def test_invalid_style_is_rejected(client):
    assert (await client.post("/me/avatar", json={"style": "dragon"})).status_code == 422


async def test_login_updates_the_name_and_keeps_the_picture(users):
    async with get_sessionmaker()() as session:
        await service.set_funny_avatar(session, users["alice"], AvatarStyle.SURPRISE)
        me = Me("alice", "Alice R.", "Roma", frozenset({61}))
        user = await service.upsert_from_intra(session, me)
        await session.commit()
        assert user.id == users["alice"].id
        assert user.display_name == "Alice R." and user.has_funny_avatar
