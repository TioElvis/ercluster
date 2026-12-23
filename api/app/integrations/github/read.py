"""Listing the repository and reading single files, without cloning anything."""

from __future__ import annotations

from dataclasses import dataclass

from ...core.config import Settings
from .client import contents_url, expect, github, repo_url
from .errors import GithubNotFound


@dataclass(frozen=True)
class Blob:
    path: str  # from the repository root
    size: int


async def list_blobs(settings: Settings) -> list[Blob]:
    """Every file of the branch: names and sizes only, no content."""
    url = repo_url(settings, f"git/trees/{settings.github_branch}")
    async with github(settings, timeout=10.0) as client:
        tree = expect(await client.get(url, params={"recursive": "1"}), 200).json()
    return [
        Blob(item["path"], int(item.get("size") or 0))
        for item in tree.get("tree") or []
        if item.get("type") == "blob" and item.get("path")
    ]


async def read_file(settings: Settings, path: str, max_bytes: int) -> bytes:
    """One file's bytes. Anything over ``max_bytes`` counts as not found and is
    abandoned without being buffered."""
    async with github(settings, timeout=10.0) as client:
        async with client.stream(
            "GET",
            contents_url(settings, path),
            params={"ref": settings.github_branch},
            headers={"Accept": "application/vnd.github.raw"},
        ) as response:
            if response.status_code == 404:
                raise GithubNotFound(path)
            expect(response, 200)
            declared = response.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > max_bytes:
                raise GithubNotFound(f"{path}: too large")
            data = bytearray()
            async for chunk in response.aiter_bytes():
                data += chunk
                if len(data) > max_bytes:
                    raise GithubNotFound(f"{path}: too large")
    return bytes(data)
