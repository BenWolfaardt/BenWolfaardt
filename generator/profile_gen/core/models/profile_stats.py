"""Headline counts for the stack panel."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProfileStats:
    contributions: int
    """Commit contributions in the last year."""
    pull_requests: int
    """Pull request contributions in the last year."""
    public_repos: int
    """Public repositories the user owns."""
