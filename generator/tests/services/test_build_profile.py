from __future__ import annotations

from datetime import date, timedelta

import pytest

from profile_gen.core.exceptions import ContributionsUnavailable
from profile_gen.core.models.profile_stats import ProfileStats
from profile_gen.services.build_profile import BuildProfileRequest, BuildProfileService
from tests.core.builders import make_commit
from tests.fakes import FakeClock, FakeContributions, FakeRecentCommits, FakeSitePosts, FakeStats


TODAY = date(2026, 12, 16)
SINCE = TODAY - timedelta(days=60)


STATS = ProfileStats(contributions=4292, public_repos=35)


def _service(
    contributions: FakeContributions,
    commits: FakeRecentCommits,
    stats: FakeStats | None = None,
    site: FakeSitePosts | None = None,
) -> BuildProfileService:
    return BuildProfileService(
        contributions=contributions,
        commits=commits,
        stats=stats or FakeStats(STATS),
        site=site or FakeSitePosts(),
        clock=FakeClock(TODAY + timedelta(days=1)),
    )


def _active_contributions() -> FakeContributions:
    fake = FakeContributions()
    for i in range(61):
        fake.seed(SINCE + timedelta(days=i), 1 + i % 3)
    return fake


def test_reads_the_calendar_up_to_the_last_complete_day() -> None:
    contributions = _active_contributions()

    _service(contributions, FakeRecentCommits()).run(BuildProfileRequest(login="BenWolfaardt", since=SINCE))

    assert contributions.calls == [("BenWolfaardt", SINCE, TODAY)]


def test_view_carries_the_chain_strip_streaks_and_totals() -> None:
    result = _service(_active_contributions(), FakeRecentCommits()).run(
        BuildProfileRequest(login="BenWolfaardt", since=SINCE)
    )

    view = result.view
    assert len(view.blocks) == 8
    assert view.blocks[-1].day == TODAY
    assert len(view.strip) == 60
    assert view.chain_days == 61
    assert view.total_txs == sum(1 + i % 3 for i in range(61))
    assert view.streaks.current == 61
    assert view.labelled is True


def test_public_commits_label_the_blocks() -> None:
    commits = FakeRecentCommits()
    commits.seed(make_commit(day=TODAY, sha="1234567", repo="gasometer", subject="Add chart"))

    result = _service(_active_contributions(), commits).run(
        BuildProfileRequest(login="BenWolfaardt", since=SINCE)
    )

    assert result.view.blocks[-1].txs[0].label == "1234567 gasometer: Add chart"


def test_missing_public_commits_degrade_to_unlabelled_transactions() -> None:
    commits = FakeRecentCommits()
    commits.fail_with = "rate limited"

    result = _service(_active_contributions(), commits).run(
        BuildProfileRequest(login="BenWolfaardt", since=SINCE)
    )

    assert result.view.labelled is False
    assert all(tx.label is None for block in result.view.blocks for tx in block.txs)


def test_unavailable_contributions_fail_the_run() -> None:
    contributions = FakeContributions()
    contributions.fail_with = "bad credentials"

    with pytest.raises(ContributionsUnavailable, match="bad credentials"):
        _service(contributions, FakeRecentCommits()).run(
            BuildProfileRequest(login="BenWolfaardt", since=SINCE)
        )


def test_stats_cover_the_last_year_ending_on_the_last_complete_day() -> None:
    stats = FakeStats(STATS)

    result = _service(_active_contributions(), FakeRecentCommits(), stats).run(
        BuildProfileRequest(login="BenWolfaardt", since=SINCE)
    )

    assert stats.calls == [("BenWolfaardt", TODAY - timedelta(days=364), TODAY)]
    assert result.view.stats == STATS


def test_unavailable_stats_fail_the_run() -> None:
    stats = FakeStats()
    stats.fail_with = "rate limited"

    with pytest.raises(ContributionsUnavailable, match="rate limited"):
        _service(_active_contributions(), FakeRecentCommits(), stats).run(
            BuildProfileRequest(login="BenWolfaardt", since=SINCE)
        )
