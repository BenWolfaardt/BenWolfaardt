"""GitHub REST: labels for transactions, from the user's own public pushes."""

from __future__ import annotations

import re

from datetime import UTC, datetime
from typing import Any

import httpx

from profile_gen.core.exceptions import CommitsUnavailable
from profile_gen.core.models.public_commit import PublicCommit


API_URL = "https://api.github.com"

_EVENT_PAGE_SIZE = 100
_SUBJECT_MAX = 48
_NO_PARENT = "0" * 40
# A push whose refs were deleted or force-pushed away cannot be compared; that is expected, not a failure.
_GONE = (httpx.codes.NOT_FOUND, httpx.codes.UNPROCESSABLE_ENTITY)
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


class GitHubPublicCommitsAdapter:
    """Implements `RecentCommitsPort` from public push events.

    A push event no longer carries its commits, so each push costs one compare (or one commit, for a new
    branch). Only repositories the user owns are read, so no organisation repository is ever named.
    """

    def __init__(
        self,
        token: str,
        *,
        client: httpx.Client | None = None,
        api_url: str = API_URL,
        max_pages: int = 3,
        max_pushes: int = 30,
    ) -> None:
        self._token = token
        self._api_url = api_url
        self._max_pages = max_pages
        self._max_pushes = max_pushes
        self._owns_client = client is None
        self._client = client if client is not None else httpx.Client(timeout=30.0)

    def close(self) -> None:
        """Close the HTTP client, only when this adapter created it."""
        if self._owns_client:
            self._client.close()

    def recent(self, login: str, limit: int) -> list[PublicCommit]:
        pushes = self._own_pushes(login)[: self._max_pushes]
        found: list[tuple[datetime, PublicCommit]] = []
        for push in pushes:
            found.extend(self._commits_of(push, login))
        found.sort(key=lambda pair: pair[0], reverse=True)
        return [commit for _, commit in found[:limit]]

    def _own_pushes(self, login: str) -> list[dict[str, Any]]:
        pushes: list[dict[str, Any]] = []
        for page in range(1, self._max_pages + 1):
            events = self._get_json(
                f"/users/{login}/events/public", {"per_page": _EVENT_PAGE_SIZE, "page": page}
            )
            pushes.extend(e for e in events if e["type"] == "PushEvent" and _owner(e) == login.lower())
            if len(events) < _EVENT_PAGE_SIZE:
                break
        return pushes

    def _commits_of(self, push: dict[str, Any], login: str) -> list[tuple[datetime, PublicCommit]]:
        repo_full = push["repo"]["name"]
        before, head = push["payload"]["before"], push["payload"]["head"]
        if before == _NO_PARENT:
            raw = self._get_json_or_none(f"/repos/{repo_full}/commits/{head}", {})
            raw_commits = [raw] if raw is not None else []
        else:
            compared = self._get_json_or_none(f"/repos/{repo_full}/compare/{before}...{head}", {})
            raw_commits = compared["commits"] if compared is not None else []
        repo = repo_full.split("/", 1)[1]
        return [_to_commit(raw, repo) for raw in raw_commits if _authored_by(raw, login)]

    def _get_json_or_none(self, path: str, params: dict[str, Any]) -> Any:  # noqa: ANN401
        response = self._get(path, params)
        if response.status_code in _GONE:
            return None
        return self._decode(response, path)

    def _get_json(self, path: str, params: dict[str, Any]) -> Any:  # noqa: ANN401
        return self._decode(self._get(path, params), path)

    def _get(self, path: str, params: dict[str, Any]) -> httpx.Response:
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/vnd.github+json"}
        try:
            return self._client.get(f"{self._api_url}{path}", params=params, headers=headers)
        except httpx.HTTPError as exc:
            reason = f"network error: {type(exc).__name__}"
            raise CommitsUnavailable(reason) from exc

    @staticmethod
    def _decode(response: httpx.Response, path: str) -> Any:  # noqa: ANN401
        if response.status_code != httpx.codes.OK:
            reason = f"GitHub answered HTTP {response.status_code} for {path}"
            raise CommitsUnavailable(reason)
        try:
            return response.json()
        except ValueError as exc:
            reason = f"GitHub answered with something that is not JSON for {path}"
            raise CommitsUnavailable(reason) from exc


def _owner(event: dict[str, Any]) -> str:
    return str(event["repo"]["name"]).split("/", 1)[0].lower()


def _authored_by(raw: dict[str, Any], login: str) -> bool:
    """A push can carry other people's commits (a synced fork, a merged PR); only the user's own are labels."""
    author = raw.get("author") or {}
    return str(author.get("login", "")).lower() == login.lower()


def _to_commit(raw: dict[str, Any], repo: str) -> tuple[datetime, PublicCommit]:
    authored = datetime.fromisoformat(raw["commit"]["author"]["date"]).astimezone(UTC)
    subject = _subject(raw["commit"]["message"])
    return authored, PublicCommit(day=authored.date(), sha=raw["sha"][:7], repo=repo, subject=subject)


def _subject(message: str) -> str:
    """First line, without control characters: one of them makes the SVG ill-formed and fails the daily run."""
    first_line = _CONTROL.sub(" ", message.splitlines()[0]) if message else ""
    if len(first_line) <= _SUBJECT_MAX:
        return first_line
    return first_line[: _SUBJECT_MAX - 1] + "…"
