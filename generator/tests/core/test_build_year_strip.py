from __future__ import annotations

from datetime import date, timedelta
from itertools import pairwise

import pytest

from profile_gen.core.interactors.build_year_strip import build_year_strip
from tests.core.builders import make_days


TODAY = date(2026, 12, 16)  # a Wednesday


def _year_of(counts_by_offset: dict[int, int]) -> list:
    start = TODAY - timedelta(days=400)
    counts = [counts_by_offset.get(-(400 - i), 0) for i in range(401)]
    return make_days(start, counts)


def test_strip_has_fifty_three_weekly_columns_ending_in_the_current_week() -> None:
    weeks = build_year_strip(_year_of({}))

    assert len(weeks) == 53
    assert weeks[-1].week_start == date(2026, 12, 13)  # the Sunday before today
    assert [w.is_current for w in weeks] == [False] * 52 + [True]
    assert all(b.week_start - a.week_start == timedelta(days=7) for a, b in pairwise(weeks))


def test_week_total_sums_its_days() -> None:
    # Dec 16 and 15 are Wed and Tue, Dec 13 is the Sunday; Dec 12 is the Saturday before, Dec 9 a Wednesday.
    weeks = build_year_strip(_year_of({0: 2, -1: 3, -3: 5, -4: 7, -7: 4}))

    assert weeks[-1].total == 2 + 3 + 5
    assert weeks[-2].total == 7 + 4


def test_days_before_the_data_start_count_as_zero() -> None:
    weeks = build_year_strip(make_days(TODAY - timedelta(days=10), [1] * 11))

    assert weeks[0].total == 0
    assert weeks[-1].total > 0


@pytest.mark.parametrize(
    ("today", "week_start"),
    [
        (date(2026, 12, 13), date(2026, 12, 13)),
        (date(2026, 12, 19), date(2026, 12, 13)),
        (date(2026, 12, 20), date(2026, 12, 20)),
    ],
    ids=["sunday", "saturday", "next-sunday"],
)
def test_the_current_week_starts_on_the_sunday_on_or_before_today(today: date, week_start: date) -> None:
    days = make_days(today - timedelta(days=400), [0] * 400 + [1])

    weeks = build_year_strip(days)

    assert weeks[-1].week_start == week_start
    assert weeks[-1].total == 1
