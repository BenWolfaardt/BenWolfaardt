"""Weekly totals for the thin year strip under the chain."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta

from profile_gen.core.models.chain_view import WeekColumn
from profile_gen.core.models.contribution_day import ContributionDay


def build_year_strip(days: Sequence[ContributionDay], *, weeks: int = 53) -> tuple[WeekColumn, ...]:
    """`weeks` Sunday-based columns ending in the week of the last day, which is today.

    Days missing from `days` count as zero, so a short history still gives a full strip.
    """
    today = days[-1].day
    current_start = _sunday_on_or_before(today)
    totals: defaultdict[date, int] = defaultdict(int)
    for entry in days:
        totals[_sunday_on_or_before(entry.day)] += entry.count

    starts = [current_start - timedelta(days=7 * (weeks - 1 - i)) for i in range(weeks)]
    return tuple(WeekColumn(week_start=s, total=totals[s], is_current=s == current_start) for s in starts)


def _sunday_on_or_before(day: date) -> date:
    return day - timedelta(days=(day.weekday() + 1) % 7)
