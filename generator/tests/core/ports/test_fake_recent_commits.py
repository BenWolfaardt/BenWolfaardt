from __future__ import annotations

from datetime import date

import pytest

from profile_gen.core.exceptions import CommitsUnavailable
from profile_gen.core.ports.recent_commits import RecentCommitsPort
from tests.core.builders import make_commit
from tests.core.ports.recent_commits_contract import RecentCommitsContract
from tests.fakes import FakeRecentCommits


class TestFakeRecentCommits(RecentCommitsContract):
    def port(self) -> RecentCommitsPort:
        fake = FakeRecentCommits()
        for day in (date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 3)):
            fake.seed(make_commit(day=day))
        return fake

    def test_failure_is_a_core_exception(self) -> None:
        fake = FakeRecentCommits()
        fake.fail_with = "rate limited"

        with pytest.raises(CommitsUnavailable, match="rate limited"):
            fake.recent("BenWolfaardt", 5)
