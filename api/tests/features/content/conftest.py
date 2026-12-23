"""GitHub is always mocked: no real content is ever read."""

from __future__ import annotations

import pytest
import respx

from app.core.config import get_settings

REPO = "https://api.github.com/repos/owner/content"


@pytest.fixture
def github():
    with respx.mock(assert_all_called=False) as mock:
        yield mock


@pytest.fixture
def special(monkeypatch):
    def _set(logins: str):
        monkeypatch.setattr(get_settings(), "github_special_users", logins)

    _set("")
    return _set


@pytest.fixture
def new_file(github):
    """Nothing exists yet and every write is accepted."""
    github.get(url__startswith=f"{REPO}/contents/", name="get").respond(404)
    return github.put(url__startswith=f"{REPO}/contents/", name="put").respond(
        201, json={"content": {"html_url": "https://github.com/owner/content/blob/main/x"}}
    )


@pytest.fixture
def upload(client, new_file):
    async def _upload(path="a.md", content="ciao", section="material", **extra):
        body = {"section": section, "path": path, "content": content, **extra}
        return await client.post("/content/contribute", json=body)

    return _upload


@pytest.fixture
def tree(github):
    def _set(*paths: str):
        items = [{"path": p, "type": "blob", "size": 5} for p in paths]
        github.get(url__startswith=f"{REPO}/git/trees/", name="tree").respond(
            200, json={"tree": items}
        )

    return _set
