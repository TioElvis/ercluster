"""Commits straight to the branch, attributed to the student."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ...core.config import Settings
from .client import contents_url, expect, github, repo_url
from .errors import GithubNotFound, GithubProtected


@dataclass(frozen=True)
class Author:
    login: str
    name: str | None

    def payload(self) -> dict[str, dict[str, str]]:
        person = {
            "name": self.name or self.login,
            "email": f"{self.login}@users.noreply.github.com",
        }
        return {"author": person, "committer": person}


def _web_url(settings: Settings, tail: str) -> str:
    return f"https://github.com/{settings.github_repo}/{tail}"


async def _sha_of(client: httpx.AsyncClient, settings: Settings, path: str) -> str | None:
    """The blob sha of an existing file, or None if there is no file there."""
    response = await client.get(
        contents_url(settings, path), params={"ref": settings.github_branch}
    )
    if expect(response, 200, 404).status_code == 404:
        return None
    body = response.json()
    return body.get("sha") if isinstance(body, dict) else None  # a list: a folder


async def put_file(
    settings: Settings,
    path: str,
    content_b64: str,
    *,
    author: Author,
    message: str | None,
    allow_overwrite: bool,
) -> tuple[str, bool]:
    """Create or replace one file. Returns ``(web url, replaced)``."""
    async with github(settings) as client:
        sha = await _sha_of(client, settings, path)
        if sha and not allow_overwrite:
            raise GithubProtected(path)
        body = {
            "message": message or f"{'Update' if sha else 'Add'} {path}",
            "content": content_b64,
            "branch": settings.github_branch,
            **author.payload(),
        }
        if sha:
            body["sha"] = sha
        response = expect(
            await client.put(contents_url(settings, path), json=body), 200, 201
        )
    url = (response.json().get("content") or {}).get("html_url")
    return url or _web_url(settings, f"commits/{settings.github_branch}"), sha is not None


async def delete_file(
    settings: Settings, path: str, *, author: Author, message: str | None
) -> str:
    """Delete one file; return the commit's web url."""
    async with github(settings) as client:
        sha = await _sha_of(client, settings, path)
        if not sha:
            raise GithubNotFound(path)
        body = {
            "message": message or f"Delete {path}",
            "sha": sha,
            "branch": settings.github_branch,
            **author.payload(),
        }
        response = expect(
            await client.request("DELETE", contents_url(settings, path), json=body), 200
        )
    commit = response.json().get("commit") or {}
    return commit.get("html_url") or _web_url(settings, f"commits/{settings.github_branch}")


async def delete_folder(
    settings: Settings,
    folder: str,
    *,
    author: Author,
    message: str | None,
    allowed: set[str] | None,
) -> tuple[str, list[str]]:
    """Delete a folder in one commit (Git Data API, nothing is downloaded).

    With ``allowed``, every file inside must be in it: this is checked on the
    very tree the commit is built from. Returns the url and the deleted paths.
    """
    branch = settings.github_branch

    async with github(settings, timeout=30.0) as client:

        async def call(method: str, tail: str, **kwargs) -> dict:
            response = await client.request(method, repo_url(settings, tail), **kwargs)
            return expect(response, 200, 201).json()

        head = (await call("GET", f"git/ref/heads/{branch}"))["object"]["sha"]
        base = (await call("GET", f"git/commits/{head}"))["tree"]["sha"]
        tree = await call("GET", f"git/trees/{base}", params={"recursive": "1"})
        if tree.get("truncated"):  # can't check files that weren't listed
            raise GithubProtected("Repository too large to delete a folder safely")
        deleted = [
            item["path"]
            for item in tree.get("tree") or []
            if item.get("type") == "blob" and str(item.get("path", "")).startswith(f"{folder}/")
        ]
        if not deleted:
            raise GithubNotFound(folder)
        if allowed is not None and not allowed.issuperset(deleted):
            raise GithubProtected(folder)
        entries = [{"path": p, "mode": "100644", "type": "blob", "sha": None} for p in deleted]
        new_tree = await call("POST", "git/trees", json={"base_tree": base, "tree": entries})
        commit = await call(
            "POST",
            "git/commits",
            json={
                "message": message or f"Delete folder {folder}",
                "tree": new_tree["sha"],
                "parents": [head],
                **author.payload(),
            },
        )
        await call("PATCH", f"git/refs/heads/{branch}", json={"sha": commit["sha"]})
    url = commit.get("html_url") or _web_url(settings, f"commit/{commit['sha']}")
    return url, deleted
