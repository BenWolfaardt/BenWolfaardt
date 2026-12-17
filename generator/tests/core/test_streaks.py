from __future__ import annotations

from datetime import date

from profile_gen.core.interactors.streaks import compute_streaks
from tests.core.builders import make_days


START = date(2026, 1, 1)


def test_current_streak_counts_back_from_the_last_day() -> None:
    streaks = compute_streaks(make_days(START, [0, 1, 0, 2, 3, 1]))

    assert streaks.current == 3


def test_an_empty_last_day_ends_the_current_streak() -> None:
    streaks = compute_streaks(make_days(START, [0, 1, 2, 0]))

    assert (streaks.current, streaks.longest) == (0, 2)


def test_current_streak_is_zero_after_empty_days() -> None:
    streaks = compute_streaks(make_days(START, [1, 2, 0, 0]))

    assert streaks.current == 0


def test_longest_streak_is_found_anywhere() -> None:
    streaks = compute_streaks(make_days(START, [1, 1, 1, 1, 0, 1, 1]))

    assert streaks.longest == 4
    assert streaks.current == 2


def test_no_contributions_gives_zero_streaks() -> None:
    streaks = compute_streaks(make_days(START, [0, 0, 0]))

    assert (streaks.current, streaks.longest) == (0, 0)
