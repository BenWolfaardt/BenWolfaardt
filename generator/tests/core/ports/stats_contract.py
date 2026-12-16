"""Contract tests every `ProfileStatsPort` implementation must pass."""

from __future__ import annotations

from datetime import date

from profile_gen.core.models.profile_stats import ProfileStats
from profile_gen.core.ports.stats import ProfileStatsPort


class StatsContract:
    """Subclass and override `port` to return an implementation that reports `EXPECTED`."""

    SINCE = date(2025, 12, 17)
    UNTIL = date(2026, 12, 16)
    EXPECTED = ProfileStats(contributions=4292, pull_requests=64, public_repos=35)

    def port(self) -> ProfileStatsPort:
        raise NotImplementedError

    def test_returns_the_counts(self) -> None:
        assert self.port().stats("BenWolfaardt", self.SINCE, self.UNTIL) == self.EXPECTED

    def test_counts_are_not_negative(self) -> None:
        stats = self.port().stats("BenWolfaardt", self.SINCE, self.UNTIL)

        assert min(stats.contributions, stats.pull_requests, stats.public_repos) >= 0
