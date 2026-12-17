"""Port: the contribution calendar."""

from __future__ import annotations

from datetime import date
from typing import Protocol

from profile_gen.core.models.contribution_day import ContributionDay


class ContributionsPort(Protocol):
    """Reads per-day contribution counts for one user.

    Guarantees: one entry per calendar day in range, zero-filled, counts only, no repo names.
    Ordering: ascending by day.
    Concurrency: not thread-safe.
    """

    def days(self, login: str, since: date, until: date) -> list[ContributionDay]:
        """Return every day from `since` to `until` inclusive.

        Raises:
            ContributionsUnavailable: on auth failure, rate limit or network error.
        """
        ...
