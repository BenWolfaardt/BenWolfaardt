"""Contribution streaks."""

from __future__ import annotations

from collections.abc import Sequence

from profile_gen.core.models.chain_view import Streaks
from profile_gen.core.models.contribution_day import ContributionDay


def compute_streaks(days: Sequence[ContributionDay]) -> Streaks:
    """Longest run of active days, and the run alive now.

    The last entry is today. A run is still alive when today is empty but yesterday was active,
    because the day is not over.
    """
    longest = 0
    run = 0
    for entry in days:
        run = run + 1 if entry.count > 0 else 0
        longest = max(longest, run)

    ending = list(days)
    if ending and ending[-1].count == 0:
        ending = ending[:-1]
    current = 0
    for entry in reversed(ending):
        if entry.count == 0:
            break
        current += 1
    return Streaks(current=current, longest=longest)
