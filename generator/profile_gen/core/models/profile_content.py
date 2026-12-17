"""The words on the profile. Edited in YAML, never in code."""

from __future__ import annotations

from collections.abc import Mapping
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
    icon: str
    """A name in the render adapter's icon set."""


@dataclass(frozen=True, slots=True)
class CareerNext:
    title: str
    """The role the line is heading toward, drawn as a pending node."""
    icon: str


@dataclass(frozen=True, slots=True)
class Link:
    name: str
    """File stem of the tile: `link-<name>.svg`."""
    label: str
    url: str
    icon: str
    tone: str
    """`primary` or `accent`."""


@dataclass(frozen=True, slots=True)
class NextBlock:
    ask: str
    links: tuple[Link, ...]


@dataclass(frozen=True, slots=True)
class ProfileContent:
    login: str
    since: date
    """Where the contribution history starts being read. The account creation date is enough."""
    identity: Identity
    stack: Stack
    career: tuple[CareerBlock, ...]
    career_next: CareerNext
    next_block: NextBlock
    site_published: Mapping[str, date]
    """Publish date by page slug. The sitemap only has edit dates, which reorder old pages when touched."""
