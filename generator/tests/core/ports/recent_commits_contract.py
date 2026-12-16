"""Contract tests every `RecentCommitsPort` implementation must pass."""

from __future__ import annotations

from profile_gen.core.ports.recent_commits import RecentCommitsPort


class RecentCommitsContract:
    """Subclass and override `port` to return an implementation seeded with three commits on three days."""

    def port(self) -> RecentCommitsPort:
        raise NotImplementedError

    def test_commits_come_newest_first(self) -> None:
        commits = self.port().recent("BenWolfaardt", 10)

        assert [c.day for c in commits] == sorted((c.day for c in commits), reverse=True)

    def test_limit_caps_the_result(self) -> None:
        commits = self.port().recent("BenWolfaardt", 2)

        assert len(commits) == 2

    def test_subjects_are_at_most_48_characters(self) -> None:
        commits = self.port().recent("BenWolfaardt", 10)

        assert all(len(c.subject) <= 48 for c in commits)
