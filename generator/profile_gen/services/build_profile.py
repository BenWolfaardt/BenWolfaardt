"""Reads the calendar and public commits, and builds the view every panel draws from."""

from __future__ import annotations

import logging

from dataclasses import dataclass
from datetime import date, timedelta

from profile_gen.core.exceptions import CommitsUnavailable
from profile_gen.core.interactors.build_chain import build_chain
from profile_gen.core.interactors.build_year_strip import build_year_strip
from profile_gen.core.interactors.streaks import compute_streaks
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.public_commit import PublicCommit
from profile_gen.core.ports.clock import ClockPort
from profile_gen.core.ports.contributions import ContributionsPort
from profile_gen.core.ports.recent_commits import RecentCommitsPort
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


class BuildProfileService:
    """Missing commit labels degrade the run to unlabelled transactions. A missing calendar fails it."""

    def __init__(
        self,
        *,
        contributions: ContributionsPort,
        commits: RecentCommitsPort,
        stats: ProfileStatsPort,
        clock: ClockPort,
        commit_limit: int = 100,
    ) -> None:
        self._contributions = contributions
        self._commits = commits
        self._stats = stats
        self._clock = clock
        self._commit_limit = commit_limit

    def run(self, request: BuildProfileRequest) -> BuildProfileResult:
        last_day = self._clock.today() - timedelta(days=1)
        days = self._contributions.days(request.login, request.since, last_day)
        commits, labelled = self._recent_commits(request.login)
        stats = self._stats.stats(request.login, last_day - timedelta(days=_STATS_DAYS - 1), last_day)
        blocks = build_chain(days, commits)
        return BuildProfileResult(
            view=ChainView(
                blocks=blocks,
                weeks=build_year_strip(days),
                streaks=compute_streaks(days),
                stats=stats,
                total_txs=sum(d.count for d in days),
                chain_days=blocks[-1].height + 1,
                labelled=labelled,
            )
        )

    def _recent_commits(self, login: str) -> tuple[list[PublicCommit], bool]:
        try:
            return self._commits.recent(login, self._commit_limit), True
        except CommitsUnavailable as exc:
            logger.warning("rendering unlabelled transactions: %s", exc)
            return [], False
