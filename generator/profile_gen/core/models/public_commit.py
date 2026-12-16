"""A public commit, the only source of transaction labels."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class PublicCommit:
    day: date
    sha: str
    """Seven-character abbreviated sha."""
    repo: str
    """Repository name without the owner."""
    subject: str
    """First line of the message, already truncated."""
