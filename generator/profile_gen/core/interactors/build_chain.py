"""Turns contribution days into the hash-chained blocks the explorer shows."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta
from itertools import pairwise

from profile_gen.core.exceptions import InvalidChainInput
from profile_gen.core.interactors.block_hash import GENESIS_PREV_HASH, hash_block
from profile_gen.core.models.block import Block, Tx
from profile_gen.core.models.contribution_day import ContributionDay
from profile_gen.core.models.public_commit import PublicCommit


def build_chain(
    days: Sequence[ContributionDay],
    commits: Sequence[PublicCommit],
    *,
    window: int = 8,
    max_cells: int = 24,
) -> tuple[Block, ...]:
    """Hash every day since the first contribution and return the last `window` blocks, oldest first.

    `days` is one entry per calendar day, ascending. `commits` is newest first. Raises
    `InvalidChainInput` for no days, a gap, or fewer than `window` blocks since the first contribution.
    """
    _require_contiguous(days)
    first = next((i for i, d in enumerate(days) if d.count > 0), len(days))
    chain_days = days[first:]
    if len(chain_days) < window:
        raise InvalidChainInput.too_short(len(chain_days), window)

    labels_by_day = _labels_by_day(commits)
    prev = GENESIS_PREV_HASH
    blocks: list[Block] = []
    for height, entry in enumerate(chain_days):
        digest = hash_block(entry.day, entry.count, prev)
        blocks.append(_block(height, entry, digest, prev, labels_by_day[entry.day], max_cells))
        prev = digest
    return tuple(blocks[-window:])


def _require_contiguous(days: Sequence[ContributionDay]) -> None:
    if not days:
        raise InvalidChainInput.empty()
    for previous, current in pairwise(days):
        if current.day - previous.day != timedelta(days=1):
            raise InvalidChainInput.gap(previous.day, current.day)


def _labels_by_day(commits: Sequence[PublicCommit]) -> defaultdict[date, list[str]]:
    labels: defaultdict[date, list[str]] = defaultdict(list)
    for commit in commits:
        labels[commit.day].append(f"{commit.sha} {commit.repo}: {commit.subject}")
    return labels


def _block(height: int, entry: ContributionDay, digest: str, prev: str, labels: list[str], cap: int) -> Block:
    shown = min(entry.count, cap)
    txs = tuple(Tx(label=labels[i] if i < len(labels) else None) for i in range(shown))
    return Block(
        height=height,
        day=entry.day,
        tx_count=entry.count,
        hash=digest,
        prev_hash=prev,
        txs=txs,
        overflow=entry.count - shown,
    )
