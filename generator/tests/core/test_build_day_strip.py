from __future__ import annotations

from datetime import date, timedelta
from itertools import pairwise

from profile_gen.core.interactors.build_day_strip import build_day_strip
from tests.core.builders import make_days


LAST = date(2026, 12, 15)


def _days(counts_by_offset: dict[int, int], length: int = 100) -> list:
    counts = [counts_by_offset.get(-(length - 1 - i), 0) for i in range(length)]
    return make_days(LAST - timedelta(days=length - 1), counts)


def test_strip_has_sixty_daily_columns_ending_on_the_last_day() -> None:
    strip = build_day_strip(_days({}))

    assert len(strip) == 60
    assert strip[-1].day == LAST
    assert [c.is_current for c in strip] == [False] * 59 + [True]
    assert all(b.day - a.day == timedelta(days=1) for a, b in pairwise(strip))


def test_each_column_is_that_days_count_not_a_weekly_sum() -> None:
    strip = build_day_strip(_days({0: 40, -1: 3, -2: 2, -30: 7}))

    assert [c.total for c in strip[-3:]] == [2, 3, 40]
    assert strip[-31].total == 7


def test_a_short_history_is_padded_with_zero_days() -> None:
    strip = build_day_strip(make_days(LAST - timedelta(days=9), [1] * 10))

    assert len(strip) == 60
    assert [c.total for c in strip[:50]] == [0] * 50
    assert [c.total for c in strip[50:]] == [1] * 10
