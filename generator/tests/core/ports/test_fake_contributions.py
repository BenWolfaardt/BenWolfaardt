from __future__ import annotations

import pytest

from profile_gen.core.exceptions import ContributionsUnavailable
from profile_gen.core.ports.contributions import ContributionsPort
from tests.core.ports.contributions_contract import ContributionsContract
from tests.fakes import FakeContributions


class TestFakeContributions(ContributionsContract):
    def port(self) -> ContributionsPort:
        fake = FakeContributions()
        for day, count in self.SEEDED.items():
            fake.seed(day, count)
        return fake

    def test_failure_is_a_core_exception(self) -> None:
        fake = FakeContributions()
        fake.fail_with = "boom"

        with pytest.raises(ContributionsUnavailable, match="boom"):
            fake.days("BenWolfaardt", self.SINCE, self.UNTIL)
