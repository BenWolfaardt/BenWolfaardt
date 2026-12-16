"""GitHub GraphQL: the contribution calendar and the headline counts."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from profile_gen.core.exceptions import ContributionsUnavailable
from profile_gen.core.models.contribution_day import ContributionDay
from profile_gen.core.models.profile_stats import ProfileStats


GRAPHQL_URL = "https://api.github.com/graphql"

# GitHub rejects a contributionsCollection window longer than a year, so a window is at most 365 days.
_MAX_WINDOW_DAYS = 365

_CALENDAR_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""

_STATS_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { totalContributions }
      totalPullRequestContributions
    }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
  }
}
"""


class GitHubGraphqlAdapter:
    """Implements `ContributionsPort` and `ProfileStatsPort` against GitHub's GraphQL API."""

    def __init__(
        self, token: str, *, client: httpx.Client | None = None, endpoint: str = GRAPHQL_URL
    ) -> None:
        self._token = token
        self._endpoint = endpoint
        self._owns_client = client is None
        self._client = client if client is not None else httpx.Client(timeout=30.0)

    def close(self) -> None:
        """Close the HTTP client, only when this adapter created it."""
        if self._owns_client:
            self._client.close()

    def days(self, login: str, since: date, until: date) -> list[ContributionDay]:
        _require_ordered(since, until)
        counts: dict[date, int] = {}
        for window_start, window_end in _windows(since, until):
            user = self._query(_CALENDAR_QUERY, login, window_start, window_end)
            weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
            counts.update(_counts_within(weeks, window_start, window_end))
        span = (until - since).days + 1
        return [
            ContributionDay(day=day, count=counts.get(day, 0))
            for day in (since + timedelta(days=i) for i in range(span))
        ]

    def stats(self, login: str, since: date, until: date) -> ProfileStats:
        _require_ordered(since, until)
        if (until - since).days + 1 > _MAX_WINDOW_DAYS:
            message = f"stats window {since}..{until} is longer than {_MAX_WINDOW_DAYS} days"
            raise ValueError(message)
        user = self._query(_STATS_QUERY, login, since, until)
        collection = user["contributionsCollection"]
        return ProfileStats(
            contributions=collection["contributionCalendar"]["totalContributions"],
            pull_requests=collection["totalPullRequestContributions"],
            public_repos=user["repositories"]["totalCount"],
        )

    def _query(self, query: str, login: str, start: date, end: date) -> dict[str, Any]:
        variables = {
            "login": login,
            "from": datetime.combine(start, datetime.min.time(), tzinfo=UTC).isoformat(),
            "to": datetime.combine(end, datetime.max.time(), tzinfo=UTC).replace(microsecond=0).isoformat(),
        }
        payload = self._post({"query": query, "variables": variables})
        errors = payload.get("errors")
        if errors:
            reason = "; ".join(str(e.get("message", e)) for e in errors)
            raise ContributionsUnavailable(reason)
        user: dict[str, Any] | None = (payload.get("data") or {}).get("user")
        if user is None:
            reason = f"user {login} not found or not visible to this token"
            raise ContributionsUnavailable(reason)
        return user

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            response = self._client.post(self._endpoint, json=body, headers=headers)
        except httpx.HTTPError as exc:
            reason = f"network error: {type(exc).__name__}"
            raise ContributionsUnavailable(reason) from exc
        if response.status_code != httpx.codes.OK:
            reason = f"GitHub answered HTTP {response.status_code}"
            raise ContributionsUnavailable(reason)
        try:
            payload = response.json()
        except ValueError as exc:
            reason = "GitHub answered with something that is not JSON"
            raise ContributionsUnavailable(reason) from exc
        if not isinstance(payload, dict):
            reason = "GitHub answered with an unexpected JSON shape"
            raise ContributionsUnavailable(reason)
        return payload


def _require_ordered(since: date, until: date) -> None:
    if until < since:
        message = f"until {until} is before since {since}"
        raise ValueError(message)


def _windows(since: date, until: date) -> list[tuple[date, date]]:
    windows: list[tuple[date, date]] = []
    start = since
    while start <= until:
        end = min(start + timedelta(days=_MAX_WINDOW_DAYS - 1), until)
        windows.append((start, end))
        start = end + timedelta(days=1)
    return windows


def _counts_within(weeks: list[dict[str, Any]], start: date, end: date) -> dict[date, int]:
    """The calendar returns whole weeks, so days outside the window are dropped."""
    counts: dict[date, int] = {}
    for week in weeks:
        for entry in week["contributionDays"]:
            day = date.fromisoformat(entry["date"])
            if start <= day <= end:
                counts[day] = entry["contributionCount"]
    return counts
