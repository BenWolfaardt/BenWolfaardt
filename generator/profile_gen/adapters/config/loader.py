"""Reads `configs/profile.yaml` into core dataclasses. Pydantic stays on this side of the port."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StrictStr, ValidationError

from profile_gen.core.exceptions import ConfigError
from profile_gen.core.models.profile_content import (
    CareerBlock,
    Identity,
    Link,
    NextBlock,
    ProfileContent,
    Stack,
    StackRow,
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Identity(_Strict):
    validator: StrictStr
    role: StrictStr
    focus: StrictStr
    origin: StrictStr
    home: StrictStr
    in_crypto_since: PositiveInt


class _StackRow(_Strict):
    key: StrictStr
    value: StrictStr


class _Stack(_Strict):
    rows: tuple[_StackRow, ...] = Field(min_length=1, max_length=2)  # the panel has room for two
    languages: tuple[StrictStr, ...] = Field(min_length=1)


class _CareerBlock(_Strict):
    company: StrictStr
    role: StrictStr
    years: StrictStr


class _Link(_Strict):
    label: StrictStr
    url: StrictStr


class _NextBlock(_Strict):
    headline: StrictStr
    mempool: StrictStr
    links: tuple[_Link, ...]


class _Content(_Strict):
    login: StrictStr
    since: date
    identity: _Identity
    stack: _Stack
    career: tuple[_CareerBlock, ...] = Field(min_length=1)
    next_block: _NextBlock


def load_content(path: Path) -> ProfileContent:
    """Raises `ConfigError` naming the file and every bad field."""
    raw = _read_mapping(path)
    try:
        schema = _Content.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(str(path), str(exc)) from exc
    return _to_core(schema)


def _read_mapping(path: Path) -> dict[str, object]:
    try:
        loaded = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(str(path), str(exc)) from exc
    if not isinstance(loaded, dict):
        detail = "expected a mapping at the top level"
        raise ConfigError(str(path), detail)
    return loaded


def _to_core(schema: _Content) -> ProfileContent:
    return ProfileContent(
        login=schema.login,
        since=schema.since,
        identity=Identity(**schema.identity.model_dump()),
        stack=Stack(
            rows=tuple(StackRow(key=r.key, value=r.value) for r in schema.stack.rows),
            languages=schema.stack.languages,
        ),
        career=tuple(CareerBlock(company=c.company, role=c.role, years=c.years) for c in schema.career),
        next_block=NextBlock(
            headline=schema.next_block.headline,
            mempool=schema.next_block.mempool,
            links=tuple(Link(label=link.label, url=link.url) for link in schema.next_block.links),
        ),
    )
