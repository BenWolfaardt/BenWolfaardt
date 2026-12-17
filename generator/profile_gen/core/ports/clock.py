"""Port: the current UTC day."""

from __future__ import annotations

from datetime import date
from typing import Protocol


class ClockPort(Protocol):
    """Tells which UTC day it is.

    Guarantees: a UTC calendar day.
    Ordering: none.
    Concurrency: safe, holds no state.
    """

    def today(self) -> date:
        """Return today's UTC date."""
        ...
