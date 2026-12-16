"""The portfolio palette, softened: one quiet blue, pink for what is live or next."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Theme:
    background: str = "#09131f"
    hero: str = "#0b2036"
    card: str = "#0e1c2d"
    border: str = "#1c3048"
    muted: str = "#74869a"
    primary: str = "#6cb4ee"
    cell: str = "#2f6f9e"
    ring: str = "#5cc8d8"
    purple: str = "#9172fe"
    accent: str = "#ed6aff"
    online: str = "#3fb950"
    text: str = "#e8eef5"
    radius: int = 14
    font: str = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
    sans: str = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
