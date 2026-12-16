from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_stats import ProfileStats
from profile_gen.services.build_profile import BuildProfileRequest, BuildProfileService
from tests.core.builders import make_commit
from tests.fakes import FakeClock, FakeContributions, FakeRecentCommits, FakeStats


TODAY = date(2026, 12, 16)
CONFIG = Path(__file__).resolve().parents[1] / "configs" / "profile.yaml"
STATS = ProfileStats(contributions=4292, pull_requests=64, public_repos=35)


def make_view(*, labelled: bool = True, head_count: int = 7) -> ChainView:
    since = TODAY - timedelta(days=200)
    contributions = FakeContributions()
    for i in range(201):
        contributions.seed(since + timedelta(days=i), (i * 7) % 5)
    contributions.seed(TODAY - timedelta(days=3), 31)  # overflow block
    contributions.seed(TODAY - timedelta(days=2), 0)  # empty block
    contributions.seed(TODAY, head_count)
    commits = FakeRecentCommits()
    if labelled:
        commits.seed(make_commit(day=TODAY, sha="ef1be4b", repo="gasometer", subject="Add chart & legend"))
    else:
        commits.fail_with = "rate limited"
    service = BuildProfileService(
        contributions=contributions,
        commits=commits,
        stats=FakeStats(STATS),
        clock=FakeClock(TODAY + timedelta(days=1)),
    )
    return service.run(BuildProfileRequest(login="BenWolfaardt", since=since)).view
