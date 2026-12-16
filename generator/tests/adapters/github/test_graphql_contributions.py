from __future__ import annotations

from datetime import date, timedelta

import httpx
import pytest

from profile_gen.adapters.github.graphql_contributions import GitHubGraphqlAdapter
from profile_gen.core.exceptions import ContributionsUnavailable
from profile_gen.core.models.profile_stats import ProfileStats
from profile_gen.core.ports.contributions import ContributionsPort
from profile_gen.core.ports.stats import ProfileStatsPort
from tests.adapters.github.http_fakes import calendar_payload, client_for, fixture, graphql_variables
from tests.core.ports.contributions_contract import ContributionsContract
from tests.core.ports.stats_contract import StatsContract


TOKEN = "ghp_secret_token_value"


def _calendar_handler(counts: dict[date, int], seen: list[httpx.Request] | None = None):  # noqa: ANN202
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        variables = graphql_variables(request)
        start = date.fromisoformat(variables["from"][:10])
        end = date.fromisoformat(variables["to"][:10])
        return httpx.Response(200, json=calendar_payload(counts, start, end))

    return handler


class TestGraphqlContributionsContract(ContributionsContract):
    def port(self) -> ContributionsPort:
        return GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler(self.SEEDED)))


class TestGraphqlStatsContract(StatsContract):
    def port(self) -> ProfileStatsPort:
        return GitHubGraphqlAdapter(
            TOKEN, client=client_for(lambda _: httpx.Response(200, json=fixture("stats.json")))
        )


def test_a_range_over_a_year_is_read_in_windows_of_at_most_a_year() -> None:
    seen: list[httpx.Request] = []
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({}, seen)))
    since, until = date(2024, 1, 1), date(2026, 1, 10)

    days = adapter.days("BenWolfaardt", since, until)

    assert len(days) == (until - since).days + 1
    assert len(seen) == 3
    for request in seen:
        variables = graphql_variables(request)
        span = date.fromisoformat(variables["to"][:10]) - date.fromisoformat(variables["from"][:10])
        assert span <= timedelta(days=364)


@pytest.mark.parametrize(
    ("span_days", "expected"),
    [
        (365, [(date(2024, 1, 1), date(2024, 12, 30))]),
        (366, [(date(2024, 1, 1), date(2024, 12, 30)), (date(2024, 12, 31), date(2024, 12, 31))]),
        (730, [(date(2024, 1, 1), date(2024, 12, 30)), (date(2024, 12, 31), date(2025, 12, 30))]),
        (
            731,
            [
                (date(2024, 1, 1), date(2024, 12, 30)),
                (date(2024, 12, 31), date(2025, 12, 30)),
                (date(2025, 12, 31), date(2025, 12, 31)),
            ],
        ),
    ],
)
def test_window_boundaries_are_exact(span_days: int, expected: list[tuple[date, date]]) -> None:
    seen: list[httpx.Request] = []
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({}, seen)))
    since = date(2024, 1, 1)

    adapter.days("BenWolfaardt", since, since + timedelta(days=span_days - 1))

    asked = [
        (date.fromisoformat(v["from"][:10]), date.fromisoformat(v["to"][:10]))
        for v in map(graphql_variables, seen)
    ]
    assert asked == expected


def test_the_window_covers_the_whole_of_its_first_and_last_day() -> None:
    seen: list[httpx.Request] = []
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({}, seen)))

    adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 10))

    variables = graphql_variables(seen[0])
    assert variables["from"] == "2026-01-01T00:00:00+00:00"
    assert variables["to"] == "2026-01-10T23:59:59+00:00"


def test_windows_tile_the_range_without_gaps_or_overlap() -> None:
    since = date(2024, 1, 1)
    counts = {since + timedelta(days=i): 1 for i in range(800)}
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler(counts)))

    days = adapter.days("BenWolfaardt", since, since + timedelta(days=799))

    assert all(d.count == 1 for d in days)
    assert [d.day for d in days] == [since + timedelta(days=i) for i in range(800)]


def test_days_outside_the_window_in_a_partial_week_are_ignored() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({date(2026, 1, 7): 2})))

    days = adapter.days("BenWolfaardt", date(2026, 1, 7), date(2026, 1, 8))

    assert [(d.day, d.count) for d in days] == [(date(2026, 1, 7), 2), (date(2026, 1, 8), 0)]


def test_a_single_day_range_works() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({date(2026, 1, 7): 5})))

    days = adapter.days("BenWolfaardt", date(2026, 1, 7), date(2026, 1, 7))

    assert [(d.day, d.count) for d in days] == [(date(2026, 1, 7), 5)]


def test_the_token_is_sent_as_a_bearer_header() -> None:
    seen: list[httpx.Request] = []
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({}, seen)))

    adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))

    assert seen[0].headers["Authorization"] == f"Bearer {TOKEN}"


def test_until_before_since_is_a_programming_error() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(_calendar_handler({})))

    with pytest.raises(ValueError, match="before since"):
        adapter.days("BenWolfaardt", date(2026, 1, 2), date(2026, 1, 1))


@pytest.mark.parametrize("status", [401, 403, 429, 500])
def test_a_non_200_answer_is_unavailable(status: int) -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(status)))

    with pytest.raises(ContributionsUnavailable, match=f"HTTP {status}"):
        adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))


def test_graphql_errors_are_unavailable_with_their_message() -> None:
    body = {"errors": [{"type": "RATE_LIMITED", "message": "API rate limit exceeded"}]}
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(200, json=body)))

    with pytest.raises(ContributionsUnavailable, match="API rate limit exceeded"):
        adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))


def test_an_unknown_user_is_unavailable() -> None:
    body = {"data": {"user": None}}
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(200, json=body)))

    with pytest.raises(ContributionsUnavailable, match="not found"):
        adapter.days("ghost", date(2026, 1, 1), date(2026, 1, 2))


def test_a_network_error_is_unavailable_and_chained() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        message = "no route"
        raise httpx.ConnectError(message)

    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(handler))

    with pytest.raises(ContributionsUnavailable, match="ConnectError") as caught:
        adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))
    assert isinstance(caught.value.__cause__, httpx.ConnectError)


def test_a_non_json_answer_is_unavailable() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(200, text="<html>")))

    with pytest.raises(ContributionsUnavailable, match="not JSON"):
        adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))


def test_no_failure_message_contains_the_token() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(401)))

    with pytest.raises(ContributionsUnavailable) as caught:
        adapter.days("BenWolfaardt", date(2026, 1, 1), date(2026, 1, 2))
    assert TOKEN not in str(caught.value)


def test_stats_reads_the_three_counts() -> None:
    adapter = GitHubGraphqlAdapter(
        TOKEN, client=client_for(lambda _: httpx.Response(200, json=fixture("stats.json")))
    )

    stats = adapter.stats("BenWolfaardt", date(2025, 12, 17), date(2026, 12, 16))

    assert stats == ProfileStats(contributions=4292, pull_requests=64, public_repos=35)


def test_stats_over_a_year_is_a_programming_error() -> None:
    adapter = GitHubGraphqlAdapter(
        TOKEN, client=client_for(lambda _: httpx.Response(200, json=fixture("stats.json")))
    )

    with pytest.raises(ValueError, match="longer than 365 days"):
        adapter.stats("BenWolfaardt", date(2025, 12, 16), date(2026, 12, 16))


def test_stats_failure_is_unavailable() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN, client=client_for(lambda _: httpx.Response(403)))

    with pytest.raises(ContributionsUnavailable, match="HTTP 403"):
        adapter.stats("BenWolfaardt", date(2025, 12, 17), date(2026, 12, 16))


def test_close_leaves_an_injected_client_open() -> None:
    client = client_for(lambda _: httpx.Response(200))
    GitHubGraphqlAdapter(TOKEN, client=client).close()

    assert not client.is_closed


def test_close_closes_a_client_it_created() -> None:
    adapter = GitHubGraphqlAdapter(TOKEN)
    owned = adapter._client

    adapter.close()

    assert owned.is_closed
