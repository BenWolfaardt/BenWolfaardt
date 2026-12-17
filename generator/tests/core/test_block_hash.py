from __future__ import annotations

import hashlib

from datetime import date

from profile_gen.core.interactors.block_hash import GENESIS_PREV_HASH, hash_block


def test_hash_is_sha256_of_day_count_and_previous_hash() -> None:
    expected = hashlib.sha256(f"2026-01-02:3:{GENESIS_PREV_HASH}".encode()).hexdigest()

    assert hash_block(date(2026, 1, 2), 3, GENESIS_PREV_HASH) == expected


def test_hash_changes_when_any_input_changes() -> None:
    base = hash_block(date(2026, 1, 2), 3, GENESIS_PREV_HASH)

    assert hash_block(date(2026, 1, 3), 3, GENESIS_PREV_HASH) != base
    assert hash_block(date(2026, 1, 2), 4, GENESIS_PREV_HASH) != base
    assert hash_block(date(2026, 1, 2), 3, "1" * 64) != base
