from __future__ import annotations

from datetime import date, timedelta
from itertools import pairwise

import pytest

from profile_gen.core.exceptions import InvalidChainInput
from profile_gen.core.interactors.block_hash import GENESIS_PREV_HASH, hash_block
from profile_gen.core.interactors.build_chain import build_chain
from tests.core.builders import make_commit, make_days


START = date(2026, 1, 1)


def test_window_is_the_last_eight_days_oldest_first() -> None:
    days = make_days(START, [1] * 20)

    blocks = build_chain(days, [])

    assert len(blocks) == 8
    assert [b.day for b in blocks] == [START + timedelta(days=i) for i in range(12, 20)]
    assert [b.height for b in blocks] == list(range(12, 20))


def test_hashes_form_a_chain_over_the_whole_history() -> None:
    days = make_days(START, [1, 2, 0, 3, 1, 1, 4, 2, 5, 1])

    blocks = build_chain(days, [])

    prev = GENESIS_PREV_HASH
    expected: dict[date, str] = {}
    for d in days:
        prev = hash_block(d.day, d.count, prev)
        expected[d.day] = prev
    assert all(b.hash == expected[b.day] for b in blocks)
    assert all(a.hash == b.prev_hash for a, b in pairwise(blocks))


def test_leading_empty_days_are_not_part_of_the_chain() -> None:
    days = make_days(START, [0, 0, 2] + [1] * 8)
    genesis_day = START + timedelta(days=2)

    blocks = build_chain(days, [], window=9)

    assert [b.height for b in blocks] == list(range(9))
    assert blocks[0].day == genesis_day
    assert blocks[0].hash == hash_block(genesis_day, 2, GENESIS_PREV_HASH)


def test_genesis_block_has_height_zero_and_the_genesis_parent() -> None:
    days = make_days(START, [0, 5, 1])

    blocks = build_chain(days, [], window=2)

    assert [b.height for b in blocks] == [0, 1]
    assert blocks[0].prev_hash == GENESIS_PREV_HASH


@pytest.mark.parametrize(
    ("count", "cells", "overflow"),
    [(0, 0, 0), (5, 5, 0), (24, 24, 0), (25, 24, 1), (31, 24, 7)],
)
def test_cells_are_capped_with_an_overflow_count(count: int, cells: int, overflow: int) -> None:
    days = make_days(START, [1, count])

    block = build_chain(days, [], window=2)[-1]

    assert (len(block.txs), block.overflow, block.tx_count) == (cells, overflow, count)


def test_empty_day_is_an_empty_block() -> None:
    block = build_chain(make_days(START, [3, 0]), [], window=2)[-1]

    assert block.tx_count == 0
    assert block.txs == ()


def test_public_commits_label_the_first_cells_of_their_day() -> None:
    days = make_days(START, [1, 4])
    commits = [
        make_commit(day=START + timedelta(days=1), sha="aaaaaaa", repo="gasometer", subject="One"),
        make_commit(day=START + timedelta(days=1), sha="bbbbbbb", repo="cwb", subject="Two"),
    ]

    block = build_chain(days, commits, window=2)[-1]

    assert [t.label for t in block.txs] == ["aaaaaaa gasometer: One", "bbbbbbb cwb: Two", None, None]


def test_more_commits_than_contributions_never_adds_cells() -> None:
    days = make_days(START, [1, 1])
    day = START + timedelta(days=1)
    commits = [make_commit(day=day, sha=f"{i:07d}") for i in range(3)]

    block = build_chain(days, commits, window=2)[-1]

    assert len(block.txs) == 1


def test_commits_on_other_days_do_not_label_a_block() -> None:
    days = make_days(START, [1, 2])

    block = build_chain(days, [make_commit(day=START)], window=2)[-1]

    assert [t.label for t in block.txs] == [None, None]


def test_no_days_is_rejected() -> None:
    with pytest.raises(InvalidChainInput, match="no contribution days"):
        build_chain([], [])


def test_a_gap_in_the_days_is_rejected() -> None:
    days = make_days(START, [1, 1, 1])
    del days[1]

    with pytest.raises(InvalidChainInput, match="one per calendar day"):
        build_chain(days, [], window=2)


def test_a_chain_shorter_than_the_window_is_rejected() -> None:
    with pytest.raises(InvalidChainInput, match="need at least 8"):
        build_chain(make_days(START, [0, 0, 1, 1]), [])
