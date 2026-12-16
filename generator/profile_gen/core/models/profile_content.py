"""The words on the profile. Edited in YAML, never in code."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Identity:
    validator: str
    role: str
    focus: str
    origin: str
    home: str
    in_crypto_since: int


@dataclass(frozen=True, slots=True)
class StackRow:
    key: str
    value: str


@dataclass(frozen=True, slots=True)
class Stack:
    rows: tuple[StackRow, ...]
    languages: tuple[str, ...]
    """Languages used day to day, drawn as equal segments. Not a measured share."""


@dataclass(frozen=True, slots=True)
class CareerBlock:
    company: str
    role: str
    years: str


@dataclass(frozen=True, slots=True)
class Link:
    label: str
    url: str


@dataclass(frozen=True, slots=True)
class NextBlock:
    headline: str
    mempool: str
    links: tuple[Link, ...]


@dataclass(frozen=True, slots=True)
class ProfileContent:
    login: str
    since: date
    """Where the contribution history starts being read. The account creation date is enough."""
    identity: Identity
    stack: Stack
    career: tuple[CareerBlock, ...]
    next_block: NextBlock
