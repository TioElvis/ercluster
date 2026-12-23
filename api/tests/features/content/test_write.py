from __future__ import annotations

import json

import pytest

from app.core.config import get_settings

from .conftest import REPO


def _sent(route):
    request = route.calls.last.request
    return request.url.raw_path.decode(), json.loads(request.content)


async def _delete(client, path, section="material", folder=False):
    body = {"section": section, "path": path, "folder": folder}
    return await client.post("/content/delete", json=body)


async def test_status(client, special):
    assert (await client.get("/content/status")).json() == {
        "can_archive": False,
        "max_upload_mb": 5,
    }
    special("Alice")
    assert (await client.get("/content/status")).json()["can_archive"] is True


async def test_upload_commits_as_the_student(upload, new_file):
    response = await upload("exam02/notes.md")
    assert response.json()["action"] == "created"
    path, body = _sent(new_file)
    assert path == "/repos/owner/content/contents/assets/material/exam02/notes.md"
    assert body["branch"] == "main" and body["message"] == "Add assets/material/exam02/notes.md"
    assert body["author"]["email"] == "alice@users.noreply.github.com"


@pytest.mark.parametrize(
    "path,encoded",
    [
        ("tool.exe#.md", "tool.exe%23.md"),
        ("x%2e%2e/a.md", "x%252e%252e/a.md"),
        ("x#y/a.md", "x%23y/a.md"),
    ],
)
async def test_special_characters_stay_part_of_the_name(upload, new_file, path, encoded):
    assert (await upload(path)).status_code == 200
    assert _sent(new_file)[0].endswith(f"/assets/material/{encoded}")


async def test_create_folder(client, new_file):
    body = {"section": "material", "path": "exam02/ex03", "create_folder": True}
    assert (await client.post("/content/contribute", json=body)).status_code == 200
    path, sent = _sent(new_file)
    assert path.endswith("/exam02/ex03/.gitkeep") and sent["content"] == ""


@pytest.mark.parametrize("path", ["../x.md", "a\\b.md", "/a.md", "a/", "a//b.md", ".hidden"])
async def test_bad_paths(upload, github, path):
    assert (await upload(path)).status_code == 400
    assert not github.calls


@pytest.mark.parametrize(
    "path,content,extra,status",
    [
        ("a.exe", "hi", {}, 415),
        ("a.pdf", "bm90IGEgcGRm", {"encoding": "base64"}, 422),
        ("a.md", "%%%", {"encoding": "base64"}, 400),
        ("a.md", "", {}, 400),
    ],
)
async def test_bad_files(upload, github, path, content, extra, status):
    assert (await upload(path, content, **extra)).status_code == status
    assert not github.calls


async def test_size_limit(upload, monkeypatch):
    assert (await upload(content="a" * (2 * 1024 * 1024))).status_code == 200
    monkeypatch.setattr(get_settings(), "max_upload_mb", 1)
    response = await upload(content="a" * (1024 * 1024 + 1))
    assert response.status_code == 413 and "max 1 MiB" in response.json()["detail"]


async def test_archive_is_for_special_users(client, upload, special, github):
    assert (await upload(section="archive")).status_code == 403
    assert (await _delete(client, "a.md", "archive")).status_code == 403
    assert not github.calls
    special("alice")
    assert (await upload(section="archive")).status_code == 200


async def test_only_the_uploader_replaces(client, users, upload, special, github):
    special("bob")  # no override in Materiale
    await upload()
    github["get"].respond(200, json={"sha": "s1"})
    puts = github["put"].call_count
    client.auth_ctx.current = users["bob"]
    assert (await upload()).status_code == 403
    assert github["put"].call_count == puts
    client.auth_ctx.current = users["alice"]
    assert (await upload()).json()["action"] == "updated"
    assert _sent(github["put"])[1]["sha"] == "s1"


async def test_uploader_deletes_their_file(client, upload, special, github):
    await upload("exam02/a.md")
    github["get"].respond(200, json={"sha": "abc"})
    gone = github.delete(url__startswith=f"{REPO}/contents/").respond(200, json={})
    assert (await _delete(client, "exam02/a.md")).status_code == 200
    assert _sent(gone)[1]["sha"] == "abc"
    # The record went with the file.
    assert (await _delete(client, "exam02/a.md")).status_code == 403


@pytest.mark.parametrize("path", ["a.md", "never-recorded.md"])
async def test_others_cannot_delete(client, users, upload, special, github, path):
    special("bob")
    await upload()
    calls = len(github.calls)
    client.auth_ctx.current = users["bob"]
    assert (await _delete(client, path)).status_code == 403
    assert len(github.calls) == calls


async def test_delete_missing_file(client, special, github):
    special("alice")
    github.get(url__startswith=f"{REPO}/contents/").respond(404)
    assert (await _delete(client, "nope.md", "archive")).status_code == 404


@pytest.mark.parametrize("status,expected", [(401, 409), (500, 502)])
async def test_github_refusals(upload, github, status, expected):
    github["get"].respond(status)
    assert (await upload()).status_code == expected


def _git_data(github, *paths):
    github.get(f"{REPO}/git/ref/heads/main").respond(200, json={"object": {"sha": "h1"}})
    github.get(f"{REPO}/git/commits/h1").respond(200, json={"tree": {"sha": "t1"}})
    github.get(url__startswith=f"{REPO}/git/trees/t1").respond(
        200, json={"tree": [{"path": p, "type": "blob"} for p in paths]}
    )
    new_tree = github.post(f"{REPO}/git/trees").respond(201, json={"sha": "t2"})
    github.post(f"{REPO}/git/commits").respond(201, json={"sha": "c2"})
    github.patch(f"{REPO}/git/refs/heads/main").respond(200, json={})
    return new_tree


@pytest.mark.parametrize(
    "extra,allowed",
    [((), True), (("exam02/.gitkeep",), False), (("exam02/other.md",), False)],
)
async def test_folder_delete_needs_every_file_owned(
    client, upload, special, github, extra, allowed
):
    special("alice")  # still no override in Materiale
    await upload("exam02/a.md")
    paths = [f"assets/material/{p}" for p in ("exam02/a.md", *extra)]
    new_tree = _git_data(github, *paths, "assets/material/exam02x/sibling.md")
    response = await _delete(client, "exam02", folder=True)
    assert response.status_code == (200 if allowed else 403)
    assert new_tree.called is allowed
    if allowed:
        entries = _sent(new_tree)[1]["tree"]
        assert [(e["path"], e["sha"]) for e in entries] == [
            ("assets/material/exam02/a.md", None)
        ]


async def test_listing_says_what_the_caller_may_delete(client, users, upload, tree, special):
    special("bob")
    await upload("mine/a.md")
    tree(
        "assets/material/mine/a.md",
        "assets/material/shared/b.md",
        "assets/material/shared/.gitkeep",
        "assets/archive/old/c.md",
    )
    mine = (await client.get("/content/material")).json()
    assert mine["deletable"] == ["mine/a.md"] and mine["deletable_folders"] == ["mine"]
    assert (await client.get("/content/archive")).json()["deletable"] == []
    client.auth_ctx.current = users["bob"]
    assert (await client.get("/content/material")).json()["deletable"] == []
    archive = (await client.get("/content/archive")).json()
    assert archive["deletable"] == ["old/c.md"] and archive["deletable_folders"] == ["old"]
