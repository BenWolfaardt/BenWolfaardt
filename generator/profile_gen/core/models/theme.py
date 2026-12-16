"""The portfolio palette, approximated from its oklch tokens."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Theme:
    background: str = "#030c17"
    hero: str = "#011b35"
    card: str = "#071727"
    border: str = "#1e2f41"
    muted: str = "#8291a1"
    primary: str = "#00a6f4"
    ring: str = "#00c6e2"
    purple: str = "#9172fe"
    accent: str = "#ed6aff"
    text: str = "#fafafa"
    font: str = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
