from __future__ import annotations

from datetime import date
from typing import Any

import httpx
import pytest

from profile_gen.adapters.github.public_events import GitHubPublicCommitsAdapter
from profile_gen.core.exceptions import CommitsUnavailable
from profile_gen.core.ports.recent_commits import RecentCommitsPort
from tests.adapters.github.http_fakes import client_for, fixture
from tests.core.ports.recent_commits_contract import RecentCommitsContract


TOKEN = "ghp_secret_token_value"
LOGIN = "BenWolfaardt"
PARENT = "f" * 40
HEAD = "e" * 40
NEW_BRANCH_PARENT = "0" * 40


def _push(repo: str, *, before: str = PARENT, head: str = HEAD) -> dict[str, Any]:
    return {
        "type": "PushEvent",
        "repo": {"name": repo},
        "payload": {"before": before, "head": head, "ref": "refs/heads/main", "push_id": 1},
    }


def _single_commit(sha: str, day: str, message: str) -> dict[str, Any]:
    return {"sha": sha, "author": {"login": LOGIN}, "commit": {"author": {"date": day}, "message": message}}


class FakeGitHub:
    """Routes the three endpoints the adapter uses and records every request path."""

    def __init__(self, events: list[dict[str, Any]]) -> None:
        self.events = events
        self.compare: dict[str, Any] | tuple[int, None] = fixture("compare.json")
        self.single: dict[str, Any] | tuple[int, None] = _single_commit(
            "a" * 40, "2026-01-07T10:00:00Z", "Init"
        )
        self.paths: list[str] = []
        self.event_status = 200

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.paths.append(path)
        if path.endswith("/events/public"):
            page = int(request.url.params["page"])
            size = int(request.url.params["per_page"])
            return httpx.Response(self.event_status, json=self.events[(page - 1) * size : page * size])
        target = self.compare if "/compare/" in path else self.single
        if isinstance(target, tuple):
            return httpx.Response(target[0])
        return httpx.Response(200, json=target)

    def adapter(self, **kwargs: Any) -> GitHubPublicCommitsAdapter:  # noqa: ANN401
        return GitHubPublicCommitsAdapter(TOKEN, client=client_for(self), **kwargs)


class TestPublicCommitsContract(RecentCommitsContract):
    def port(self) -> RecentCommitsPort:
        return FakeGitHub([_push("BenWolfaardt/gasometer")]).adapter()


def test_a_commit_carries_day_sha_repo_and_the_first_line_of_the_message() -> None:
    commits = FakeGitHub([_push("BenWolfaardt/gasometer")]).adapter().recent(LOGIN, 10)

    first = commits[0]
    assert first.day == date(2026, 1, 9)
    assert first.sha == "ef1be4b"
    assert first.repo == "gasometer"
    assert first.subject == "Add: find-duplicate-integer - submission-0"


def test_a_long_subject_is_cut_to_48_characters_with_an_ellipsis() -> None:
    commits = FakeGitHub([_push("BenWolfaardt/gasometer")]).adapter().recent(LOGIN, 10)

    long_one = commits[1]
    assert len(long_one.subject) == 48
    assert long_one.subject.endswith("…")


def test_the_day_is_the_utc_day_of_the_author_date() -> None:
    commits = FakeGitHub([_push("BenWolfaardt/gasometer")]).adapter().recent(LOGIN, 10)

    # 2026-01-08T23:30:00-02:00 is 2026-01-09T01:30:00Z
    assert commits[1].day == date(2026, 1, 9)


def test_commits_come_newest_first_across_pushes() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer"), _push("BenWolfaardt/cwb", head="d" * 40)])
    github.compare = {
        "commits": [
            _single_commit("1" * 40, "2026-01-01T00:00:00Z", "Older"),
            _single_commit("2" * 40, "2026-01-05T00:00:00Z", "Newer"),
        ]
    }

    commits = github.adapter().recent(LOGIN, 10)

    assert [c.subject for c in commits] == ["Newer", "Newer", "Older", "Older"]


def test_limit_caps_the_result() -> None:
    commits = FakeGitHub([_push("BenWolfaardt/gasometer")]).adapter().recent(LOGIN, 1)

    assert len(commits) == 1


def test_repositories_owned_by_others_are_never_requested() -> None:
    github = FakeGitHub([_push("ava-labs/avalanchego"), _push("aeredium/consensus")])

    commits = github.adapter().recent(LOGIN, 10)

    assert commits == []
    assert [p for p in github.paths if "/repos/" in p] == []


def test_owner_match_ignores_case() -> None:
    github = FakeGitHub([_push("benwolfaardt/gasometer")])

    assert github.adapter().recent(LOGIN, 10) != []


def test_events_that_are_not_pushes_are_ignored() -> None:
    github = FakeGitHub([{"type": "WatchEvent", "repo": {"name": "BenWolfaardt/x"}, "payload": {}}])

    assert github.adapter().recent(LOGIN, 10) == []


def test_a_push_that_created_a_branch_reads_the_head_commit() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer", before=NEW_BRANCH_PARENT)])

    commits = github.adapter().recent(LOGIN, 10)

    assert [c.subject for c in commits] == ["Init"]
    assert any("/commits/" in p for p in github.paths)
    assert not any("/compare/" in p for p in github.paths)


@pytest.mark.parametrize("status", [404, 422])
def test_a_push_whose_refs_are_gone_is_skipped_not_fatal(status: int) -> None:
    github = FakeGitHub([_push("BenWolfaardt/gone"), _push("BenWolfaardt/gasometer", head="c" * 40)])
    calls = {"n": 0}
    original = github.__call__

    def handler(request: httpx.Request) -> httpx.Response:
        if "/compare/" in request.url.path:
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(status)
        return original(request)

    adapter = GitHubPublicCommitsAdapter(TOKEN, client=client_for(handler))

    commits = adapter.recent(LOGIN, 10)

    assert {c.repo for c in commits} == {"gasometer"}


@pytest.mark.parametrize("status", [401, 403, 429, 500])
def test_an_events_failure_is_unavailable(status: int) -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer")])
    github.event_status = status

    with pytest.raises(CommitsUnavailable, match=f"HTTP {status}"):
        github.adapter().recent(LOGIN, 10)


def test_a_compare_server_error_is_unavailable() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer")])
    github.compare = (500, None)

    with pytest.raises(CommitsUnavailable, match="HTTP 500"):
        github.adapter().recent(LOGIN, 10)


def test_a_network_error_is_unavailable_and_chained() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        message = "no route"
        raise httpx.ConnectError(message)

    adapter = GitHubPublicCommitsAdapter(TOKEN, client=client_for(handler))

    with pytest.raises(CommitsUnavailable, match="ConnectError") as caught:
        adapter.recent(LOGIN, 10)
    assert isinstance(caught.value.__cause__, httpx.ConnectError)


def test_the_token_is_sent_and_never_leaks_into_an_error() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(403)

    adapter = GitHubPublicCommitsAdapter(TOKEN, client=client_for(handler))

    with pytest.raises(CommitsUnavailable) as caught:
        adapter.recent(LOGIN, 10)
    assert seen[0].headers["Authorization"] == f"Bearer {TOKEN}"
    assert TOKEN not in str(caught.value)


def test_pages_are_followed_until_a_short_page_and_never_past_the_cap() -> None:
    noise = {"type": "WatchEvent", "repo": {"name": "x/y"}, "payload": {}}
    github = FakeGitHub([noise] * 1000)

    github.adapter(max_pages=3).recent(LOGIN, 10)

    assert [p for p in github.paths if p.endswith("/events/public")] == [
        "/users/BenWolfaardt/events/public"
    ] * 3


def test_a_short_first_page_stops_paging() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer")])

    github.adapter().recent(LOGIN, 10)

    assert len([p for p in github.paths if p.endswith("/events/public")]) == 1


def test_at_most_max_pushes_are_expanded() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer", head=f"{i:040d}") for i in range(10)])

    github.adapter(max_pushes=4).recent(LOGIN, 100)

    assert len([p for p in github.paths if "/compare/" in p]) == 4


def test_close_leaves_an_injected_client_open_and_closes_an_owned_one() -> None:
    client = client_for(lambda _: httpx.Response(200, json=[]))
    GitHubPublicCommitsAdapter(TOKEN, client=client).close()
    assert not client.is_closed

    owned = GitHubPublicCommitsAdapter(TOKEN)
    inner = owned._client
    owned.close()
    assert inner.is_closed


@pytest.mark.parametrize("message", ["fix\x1bthing", "fix\x08thing", "fix\x00thing"])
def test_control_characters_never_reach_the_subject(message: str) -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer")])
    github.compare = {"commits": [_single_commit("1" * 40, "2026-01-01T00:00:00Z", message)]}

    commits = github.adapter().recent(LOGIN, 10)

    assert [c.subject for c in commits] == ["fix thing"]


def test_commits_by_other_authors_in_a_push_are_not_labels() -> None:
    github = FakeGitHub([_push("BenWolfaardt/gasometer")])
    theirs = {
        **_single_commit("2" * 40, "2026-01-05T00:00:00Z", "Theirs"),
        "author": {"login": "someone-else"},
    }
    unlinked = {**_single_commit("3" * 40, "2026-01-05T00:00:00Z", "Unlinked"), "author": None}
    mine = _single_commit("1" * 40, "2026-01-01T00:00:00Z", "Mine")
    github.compare = {"commits": [theirs, unlinked, mine]}

    commits = github.adapter().recent(LOGIN, 10)

    assert [c.subject for c in commits] == ["Mine"]
