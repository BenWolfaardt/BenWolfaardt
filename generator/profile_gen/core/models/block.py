"""A day on the chain, and the transactions it holds."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Tx:
    label: str | None
    """`<sha> <repo>: <subject>` from a public push, None when unknown."""


@dataclass(frozen=True, slots=True)
class Block:
    height: int
    """Days since the first contribution. The genesis block is 0."""
    day: date
    tx_count: int
    hash: str
    """Full sha256 hex digest, see `hash_block`."""
    prev_hash: str
    txs: tuple[Tx, ...]
    """The first transactions of the day, capped. One per drawn cell."""
    overflow: int
    """Transactions beyond the cap, drawn as `+N`."""

    @property
    def short_hash(self) -> str:
        return self.hash[:4]
