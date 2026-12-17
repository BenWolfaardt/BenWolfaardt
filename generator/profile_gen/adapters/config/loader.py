"""Reads `configs/profile.yaml` into core dataclasses. Pydantic stays on this side of the port."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import yaml

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StrictStr, ValidationError

from profile_gen.core.exceptions import ConfigError
from profile_gen.core.models.profile_content import (
    CareerBlock,
    CareerNext,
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
    icon: StrictStr


class _CareerNext(_Strict):
    title: StrictStr
    icon: StrictStr


class _Link(_Strict):
    name: StrictStr
    label: StrictStr
    url: StrictStr
    icon: StrictStr
    tone: Literal["primary", "accent"]


class _NextBlock(_Strict):
    ask: StrictStr
    links: tuple[_Link, ...]


class _Content(_Strict):
    login: StrictStr
    since: date
    identity: _Identity
    stack: _Stack
    career: tuple[_CareerBlock, ...] = Field(min_length=1)
    career_next: _CareerNext
    next_block: _NextBlock
    site_published: dict[str, date] = Field(default_factory=dict)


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
        career=tuple(
            CareerBlock(company=c.company, role=c.role, years=c.years, icon=c.icon) for c in schema.career
        ),
        career_next=CareerNext(title=schema.career_next.title, icon=schema.career_next.icon),
        next_block=NextBlock(
            ask=schema.next_block.ask,
            links=tuple(
                Link(name=x.name, label=x.label, url=x.url, icon=x.icon, tone=x.tone)
                for x in schema.next_block.links
            ),
        ),
        site_published=schema.site_published,
    )
