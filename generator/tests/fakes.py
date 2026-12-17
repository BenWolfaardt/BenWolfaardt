"""Fakes that satisfy the core ports structurally. Every port has one, and the contract suites run on them."""

from __future__ import annotations

from datetime import date, timedelta

from profile_gen.core.exceptions import CommitsUnavailable, ContributionsUnavailable, SiteUnavailable
from profile_gen.core.models.contribution_day import ContributionDay
from profile_gen.core.models.profile_stats import ProfileStats
from profile_gen.core.models.public_commit import PublicCommit
from profile_gen.core.models.site_post import SitePost


class FakeContributions:
    def __init__(self) -> None:
        self._counts: dict[date, int] = {}
        self.fail_with: str | None = None
        self.calls: list[tuple[str, date, date]] = []

    def seed(self, day: date, count: int) -> None:
        self._counts[day] = count

    def days(self, login: str, since: date, until: date) -> list[ContributionDay]:
        self.calls.append((login, since, until))
        if self.fail_with is not None:
            raise ContributionsUnavailable(self.fail_with)
        span = (until - since).days + 1
        return [
            ContributionDay(
                day=since + timedelta(days=i), count=self._counts.get(since + timedelta(days=i), 0)
            )
            for i in range(span)
        ]


class FakeRecentCommits:
    def __init__(self) -> None:
        self._commits: list[PublicCommit] = []
        self.fail_with: str | None = None

    def seed(self, commit: PublicCommit) -> None:
        self._commits.append(commit)

    def recent(self, login: str, limit: int) -> list[PublicCommit]:
        if self.fail_with is not None:
            raise CommitsUnavailable(self.fail_with)
        return sorted(self._commits, key=lambda c: c.day, reverse=True)[:limit]


class FakeClock:
    def __init__(self, today: date) -> None:
        self._today = today

    def today(self) -> date:
        return self._today


class FakeStats:
    def __init__(self, stats: ProfileStats | None = None) -> None:
        self._stats = stats or ProfileStats(contributions=0, public_repos=0)
        self.fail_with: str | None = None
        self.calls: list[tuple[str, date, date]] = []

    def stats(self, login: str, since: date, until: date) -> ProfileStats:
        self.calls.append((login, since, until))
        if self.fail_with is not None:
            raise ContributionsUnavailable(self.fail_with)
        return self._stats


class FakeSitePosts:
    def __init__(self) -> None:
        self._posts: list[SitePost] = []
        self.fail_with: str | None = None

    def seed(self, post: SitePost) -> None:
        self._posts.append(post)

    def latest(self, limit: int) -> list[SitePost]:
        if self.fail_with is not None:
            raise SiteUnavailable(self.fail_with)
        return sorted(self._posts, key=lambda p: p.modified, reverse=True)[:limit]
