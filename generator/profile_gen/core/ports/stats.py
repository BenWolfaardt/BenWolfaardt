"""Port: headline counts."""

from __future__ import annotations

from datetime import date
from typing import Protocol

from profile_gen.core.models.profile_stats import ProfileStats


class ProfileStatsPort(Protocol):
    """Reads headline counts for one user.

    Guarantees: commit and pull request contributions in the range, and the count of public repositories
    the user owns. Counts only, no names.
    Ordering: none.
    Concurrency: not thread-safe.
    """

    def stats(self, login: str, since: date, until: date) -> ProfileStats:
        """Return the counts for `since` to `until` inclusive, at most one year.

        Raises:
            ContributionsUnavailable: on auth failure, rate limit or network error.
        """
        ...
