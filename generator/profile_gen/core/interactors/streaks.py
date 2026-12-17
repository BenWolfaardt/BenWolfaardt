"""Contribution streaks."""

from __future__ import annotations

from collections.abc import Sequence

from profile_gen.core.models.chain_view import Streaks
from profile_gen.core.models.contribution_day import ContributionDay


def compute_streaks(days: Sequence[ContributionDay]) -> Streaks:
    """Longest run of active days, and the run that ends on the last day.

    The last day is complete, so an empty one ends the current streak.
    """
    longest = 0
    run = 0
    for entry in days:
        run = run + 1 if entry.count > 0 else 0
        longest = max(longest, run)
    return Streaks(current=run, longest=longest)
