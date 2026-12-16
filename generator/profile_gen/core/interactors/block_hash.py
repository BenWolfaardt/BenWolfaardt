"""The hash that links one day to the one before it."""

from __future__ import annotations

import hashlib

from datetime import date


GENESIS_PREV_HASH = "0" * 64


def hash_block(day: date, tx_count: int, prev_hash: str) -> str:
    """sha256 of `<ISO day>:<tx count>:<previous hash>`, so anyone can recompute the chain."""
    return hashlib.sha256(f"{day.isoformat()}:{tx_count}:{prev_hash}".encode()).hexdigest()
