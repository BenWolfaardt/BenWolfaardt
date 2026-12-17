"""Builders for core test data."""

from __future__ import annotations

from datetime import date, timedelta

from profile_gen.core.models.contribution_day import ContributionDay
from profile_gen.core.models.public_commit import PublicCommit


def make_days(start: date, counts: list[int]) -> list[ContributionDay]:
    return [ContributionDay(day=start + timedelta(days=i), count=c) for i, c in enumerate(counts)]


def make_commit(
    *, day: date, sha: str = "abc1234", repo: str = "gasometer", subject: str = "Fix typo"
) -> PublicCommit:
    return PublicCommit(day=day, sha=sha, repo=repo, subject=subject)
