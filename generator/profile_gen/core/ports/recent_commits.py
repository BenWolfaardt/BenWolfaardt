"""Port: recent public commits, used only for transaction labels."""

from __future__ import annotations

from typing import Protocol

from profile_gen.core.models.public_commit import PublicCommit


class RecentCommitsPort(Protocol):
    """Reads recent public commits of one user.

    Guarantees: public commits only, in repositories the user owns, subjects truncated to 48 characters.
    Ordering: newest first.
    Concurrency: not thread-safe.
    """

    def recent(self, login: str, limit: int) -> list[PublicCommit]:
        """Return at most `limit` commits.

        Raises:
            CommitsUnavailable: on any API or network failure.
        """
        ...
