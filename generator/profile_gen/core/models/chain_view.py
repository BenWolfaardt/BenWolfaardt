"""Everything the chain panel and the stats rows need, already computed."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from profile_gen.core.models.block import Block
from profile_gen.core.models.profile_stats import ProfileStats


@dataclass(frozen=True, slots=True)
class WeekColumn:
    week_start: date
    """The Sunday opening the week."""
    total: int
    is_current: bool


@dataclass(frozen=True, slots=True)
class Streaks:
    current: int
    longest: int


@dataclass(frozen=True, slots=True)
class ChainView:
    blocks: tuple[Block, ...]
    """The visible window, oldest first. The last block is the head."""
    weeks: tuple[WeekColumn, ...]
    streaks: Streaks
    total_txs: int
    """Every contribution since the first one."""
    stats: ProfileStats
    chain_days: int
    """Blocks on the chain, genesis included."""
    labelled: bool
    """False when public commit labels were unavailable and the run degraded."""
