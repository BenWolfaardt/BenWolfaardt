"""Daily totals for the thin strip under the chain."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

from profile_gen.core.models.chain_view import DayColumn
from profile_gen.core.models.contribution_day import ContributionDay


def build_day_strip(days: Sequence[ContributionDay], *, count: int = 60) -> tuple[DayColumn, ...]:
    """The last `count` days, oldest first, ending in the last day of `days`, the head of the chain.

    Each column is the same number the chain draws for that day. Days before the first entry count as
    zero, so a short history still gives a full strip.
    """
    last = days[-1].day
    totals = {entry.day: entry.count for entry in days}
    columns = []
    for offset in range(count - 1, -1, -1):
        day = last - timedelta(days=offset)
        columns.append(DayColumn(day=day, total=totals.get(day, 0), is_current=offset == 0))
    return tuple(columns)
