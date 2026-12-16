"""One calendar day of contributions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class ContributionDay:
    day: date
    """UTC calendar day, matching GitHub's contribution calendar."""
    count: int
    """Contributions that day. Counts only, no repository names."""
