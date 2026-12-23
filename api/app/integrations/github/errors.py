"""What can go wrong when talking to GitHub."""

from __future__ import annotations


class GithubError(Exception):
    """GitHub is unreachable or rejected the operation."""


class GithubAuthError(GithubError):
    """The server token is missing, invalid or lacks permission."""


class GithubNotFound(GithubError):
    """The file or folder does not exist."""


class GithubProtected(GithubError):
    """The operation would replace or delete a file it was not allowed to."""
