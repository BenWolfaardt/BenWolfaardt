from __future__ import annotations

import pytest

from profile_gen.core.exceptions import ContributionsUnavailable
from profile_gen.core.ports.stats import ProfileStatsPort
from tests.core.ports.stats_contract import StatsContract
from tests.fakes import FakeStats


class TestFakeStats(StatsContract):
    def port(self) -> ProfileStatsPort:
        return FakeStats(self.EXPECTED)

    def test_failure_is_a_core_exception(self) -> None:
        fake = FakeStats()
        fake.fail_with = "bad credentials"

        with pytest.raises(ContributionsUnavailable, match="bad credentials"):
            fake.stats("BenWolfaardt", self.SINCE, self.UNTIL)
