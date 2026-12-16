"""A tiny GitHub, served through `httpx.MockTransport`."""

from __future__ import annotations

import json

from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "github"


def fixture(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((FIXTURES / name).read_text())
    return loaded


def client_for(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def calendar_payload(counts: dict[date, int], start: date, end: date, *, noise: int = 99) -> dict[str, Any]:
    """Whole Sunday-to-Saturday weeks around `start`..`end`, with `noise` on the days outside the window.

    GitHub returns whole weeks, so a correct adapter must ignore the noise.
    """
    cursor = start - timedelta(days=(start.weekday() + 1) % 7)
    last = end + timedelta(days=(5 - end.weekday()) % 7 + (1 if end.weekday() == 6 else 0))
    weeks: list[dict[str, Any]] = []
    while cursor <= last:
        days = []
        for offset in range(7):
            day = cursor + timedelta(days=offset)
            count = counts.get(day, 0) if start <= day <= end else noise
            days.append({"date": day.isoformat(), "contributionCount": count})
        weeks.append({"contributionDays": days})
        cursor += timedelta(days=7)
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": weeks}}}}}


def graphql_variables(request: httpx.Request) -> dict[str, Any]:
    variables: dict[str, Any] = json.loads(request.content)["variables"]
    return variables
