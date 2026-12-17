"""Reads the calendar and public commits, and builds the view every panel draws from."""

from __future__ import annotations

import logging

from dataclasses import dataclass
from datetime import date, timedelta

from profile_gen.core.exceptions import CommitsUnavailable, SiteUnavailable
from profile_gen.core.interactors.build_chain import build_chain
from profile_gen.core.interactors.build_day_strip import build_day_strip
from profile_gen.core.interactors.streaks import compute_streaks
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.public_commit import PublicCommit
from profile_gen.core.models.site_post import SitePost
from profile_gen.core.ports.clock import ClockPort
from profile_gen.core.ports.contributions import ContributionsPort
from profile_gen.core.ports.recent_commits import RecentCommitsPort
from profile_gen.core.ports.site_posts import SitePostsPort
from profile_gen.core.ports.stats import ProfileStatsPort


logger = logging.getLogger(__name__)

_STATS_DAYS = 365


@dataclass(frozen=True, slots=True)
class BuildProfileRequest:
    login: str
    since: date


@dataclass(frozen=True, slots=True)
class BuildProfileResult:
    view: ChainView
    posts: tuple[SitePost, ...]
    """Empty when the website could not be read, which keeps the previous tiles."""


class BuildProfileService:
    """Missing commit labels degrade the run to unlabelled transactions, and an unreadable website to no posts.
    A missing calendar fails it.
    """

    def __init__(
        self,
        *,
        contributions: ContributionsPort,
        commits: RecentCommitsPort,
        stats: ProfileStatsPort,
        site: SitePostsPort,
        clock: ClockPort,
        commit_limit: int = 100,
        post_limit: int = 3,
    ) -> None:
        self._contributions = contributions
        self._commits = commits
        self._stats = stats
        self._site = site
        self._clock = clock
        self._commit_limit = commit_limit
        self._post_limit = post_limit

    def run(self, request: BuildProfileRequest) -> BuildProfileResult:
        last_day = self._clock.today() - timedelta(days=1)
        days = self._contributions.days(request.login, request.since, last_day)
        commits, labelled = self._recent_commits(request.login)
        stats = self._stats.stats(request.login, last_day - timedelta(days=_STATS_DAYS - 1), last_day)
        blocks = build_chain(days, commits)
        return BuildProfileResult(
            view=ChainView(
                blocks=blocks,
                strip=build_day_strip(days),
                streaks=compute_streaks(days),
                stats=stats,
                total_txs=sum(d.count for d in days),
                chain_days=blocks[-1].height + 1,
                labelled=labelled,
            ),
            posts=self._posts(),
        )

    def _posts(self) -> tuple[SitePost, ...]:
        try:
            return tuple(self._site.latest(self._post_limit))
        except SiteUnavailable as exc:
            logger.warning("keeping the previous recent-content tiles: %s", exc)
            return ()

    def _recent_commits(self, login: str) -> tuple[list[PublicCommit], bool]:
        try:
            return self._commits.recent(login, self._commit_limit), True
        except CommitsUnavailable as exc:
            logger.warning("rendering unlabelled transactions: %s", exc)
            return [], False
