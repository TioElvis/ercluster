from __future__ import annotations

import pytest

from app.core.database import get_sessionmaker
from app.features.students import service
from app.integrations.intra42.types import Person
from app.registry import User


class _Intra:
    def __init__(self, *logins):
        self.people = [Person(login, login.title()) for login in logins]
        self.calls: list[str] = []

    async def search_logins(self, prefix, limit=6):
        self.calls.append(prefix)
        return self.people


async def _add_many(count):
    async with get_sessionmaker()() as session:
        session.add_all(
            User(login=f"stud{i:02d}", display_name=f"Studente {i}") for i in range(count)
        )
        await session.commit()


@pytest.mark.parametrize("url", ["/students", "/students/page", "/students/preview"])
async def test_requires_login(anon, url):
    assert (await anon.get(url)).status_code == 401


@pytest.mark.parametrize(
    "q,logins",
    [("ali", ["alice"]), ("Bob", ["bob"]), ("a", []), ("  ", []), ("%%", [])],
)
async def test_search(client, q, logins):
    response = await client.get("/students", params={"q": q})
    assert [u["login"] for u in response.json()] == logins


async def test_directory_pages(client):
    await _add_many(25)  # plus alice and bob

    async def page(**params):
        return (await client.get("/students/page", params=params)).json()

    first = await page(page_size=10)
    assert (first["total"], first["pages"], first["page"]) == (27, 3, 1)
    assert [u["login"] for u in first["items"]][:2] == ["alice", "bob"]
    last = await page(page=99, page_size=10)
    assert (last["page"], len(last["items"])) == (3, 7)
    assert (await page(q="stud1", page_size=5))["total"] == 10
    assert (await page(q="a"))["total"] == 27  # too short: lists everyone
    assert (await page(q="%%"))["total"] == 0  # wildcards are literal


async def test_page_size_is_bounded(client):
    assert (await client.get("/students/page?page_size=500")).status_code == 422


async def test_preview_puts_app_students_first_without_duplicates(users):
    async with get_sessionmaker()() as session:
        found = await service.preview(session, _Intra("alice", "alicia"), "ali")
    assert [(p.login, p.in_app) for p in found] == [("alice", True), ("alicia", False)]


async def test_preview_is_limited_and_skips_short_queries(users):
    intra = _Intra(*(f"zed{i}" for i in range(10)))
    async with get_sessionmaker()() as session:
        assert await service.preview(session, intra, "z") == []
        assert intra.calls == []
        assert len(await service.preview(session, intra, "ze", limit=4)) == 4
