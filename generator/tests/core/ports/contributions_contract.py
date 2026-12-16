"""Contract tests every `ContributionsPort` implementation must pass."""

from __future__ import annotations

from datetime import date
from typing import ClassVar

from profile_gen.core.ports.contributions import ContributionsPort


class ContributionsContract:
    """Subclass and override `port` to return an implementation seeded with `SEEDED`."""

    SINCE = date(2026, 1, 1)
    UNTIL = date(2026, 1, 10)
    SEEDED: ClassVar[dict[date, int]] = {date(2026, 1, 3): 4, date(2026, 1, 9): 1}

    def port(self) -> ContributionsPort:
        raise NotImplementedError

    def test_returns_one_entry_per_day_in_range_inclusive(self) -> None:
        days = self.port().days("BenWolfaardt", self.SINCE, self.UNTIL)

        assert len(days) == 10
        assert days[0].day == self.SINCE
        assert days[-1].day == self.UNTIL

    def test_days_ascend_one_at_a_time(self) -> None:
        days = self.port().days("BenWolfaardt", self.SINCE, self.UNTIL)

        assert [d.day.toordinal() for d in days] == list(
            range(self.SINCE.toordinal(), self.UNTIL.toordinal() + 1)
        )

    def test_days_without_contributions_are_zero_filled(self) -> None:
        by_day = {d.day: d.count for d in self.port().days("BenWolfaardt", self.SINCE, self.UNTIL)}

        assert by_day[date(2026, 1, 3)] == 4
        assert by_day[date(2026, 1, 9)] == 1
        assert by_day[date(2026, 1, 5)] == 0
