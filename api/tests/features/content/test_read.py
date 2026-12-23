from __future__ import annotations

import pytest

from app.features.content import store

from .conftest import REPO

FILES = (
    "assets/material/exam02/help.md",
    "assets/material/exam02/ex03/notes.md",
    "assets/material/empty/sub/.gitkeep",
    "assets/material/.hidden",
    "assets/archive/recap.pdf",
    "README.md",
)


@pytest.mark.parametrize(
    "url",
    ["/content/status", "/content/material", "/content/material/file?path=a.md"],
)
async def test_requires_login(anon, url):
    assert (await anon.get(url)).status_code == 401


async def test_listing_shows_the_section_only(client, github, tree):
    tree(*FILES)
    response = await client.get("/content/material")
    body = response.json()
    assert response.headers["cache-control"].startswith("private")
    assert [e["path"] for e in body["entries"]] == ["exam02/ex03/notes.md", "exam02/help.md"]
    assert body["folders"] == ["empty", "empty/sub", "exam02", "exam02/ex03"]
    assert "hidden" not in body and "owner/content" not in response.text
    await client.get("/content/archive")
    assert github["tree"].call_count == 1  # cached


async def test_unknown_section_and_github_down(client, github):
    assert (await client.get("/content/secrets")).status_code == 422
    github.get(url__startswith=f"{REPO}/git/trees/").respond(500)
    assert (await client.get("/content/material")).status_code == 502


async def test_text_and_file_are_proxied_and_cached(client, github):
    route = github.get(url__startswith=f"{REPO}/contents/assets/material/a.md")
    route.respond(200, content=b"# ciao")
    assert (await client.get("/content/material/raw?path=a.md")).json()["content"] == "# ciao"
    response = await client.get("/content/material/file?path=a.md")
    assert response.content == b"# ciao" and route.call_count == 1
    assert response.headers["content-disposition"].startswith("attachment")
    assert route.calls[0].request.headers["authorization"] == "Bearer test-token"


async def test_pdf_is_inline_and_framable_by_the_web_app_only(client, github):
    github.get(url__startswith=f"{REPO}/contents/").respond(200, content=b"%PDF-")
    response = await client.get("/content/material/file?path=a.pdf")
    assert response.headers["content-disposition"].startswith("inline")
    assert response.headers["content-security-policy"] == (
        "frame-ancestors 'self' http://localhost:3000"
    )
    assert "x-frame-options" not in response.headers


@pytest.mark.parametrize(
    "path", ["../x.md", "/a.md", "a/../../x.md", "a\\b.md", "a//b.md", ".hidden", "a/.git/x.md"]
)
async def test_traversal_never_reaches_github(client, github, path):
    response = await client.get("/content/material/file", params={"path": path})
    assert response.status_code == 404 and not github.calls


async def test_oversized_text_is_refused(client, github):
    github.get(url__startswith=f"{REPO}/contents/").respond(
        200, content=b"x" * (store._MAX_TEXT_BYTES + 1)
    )
    assert (await client.get("/content/material/raw?path=big.md")).status_code == 404
