"""Geometry and wording for each panel. Templates only loop and print what is computed here."""

from __future__ import annotations

import hashlib

from dataclasses import dataclass
from typing import Any

from profile_gen.adapters.render import keyframes
from profile_gen.core.exceptions import RenderError
from profile_gen.core.models.block import Block
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent
from profile_gen.core.models.theme import Theme


WIDTH = 880
PAD = 16
CHAR_W = 7.2
"""Advance of one 12px monospace character. Layouts leave slack because the real font varies."""

HEIGHTS = {"header": 88, "chain": 272, "stack": 120, "career": 76, "next": 64}

BLOCK_W = 99
BLOCK_H = 150
GAP = 8
PITCH = BLOCK_W + GAP
BLOCK_Y = 46
CELL = 12
CELL_STEP = 15
CELL_COLS = 6
_MAX_KEY = 8
_MAX_LABEL = 56


@dataclass(frozen=True, slots=True)
class Panel:
    """What a template needs: its file, its size and its context."""

    name: str
    template: str
    height: int
    title: str
    desc: str
    context: dict[str, Any]


def header_panel(content: ProfileContent, theme: Theme) -> Panel:
    ident = content.identity
    desc = (
        f"Block validated, {content.login.lower()}. Validator {ident.validator}. {ident.role}, "
        f"{ident.focus} focus. {ident.origin} to {ident.home}. In crypto since {ident.in_crypto_since}."
    )
    context: dict[str, Any] = {
        "t": theme,
        "login": content.login.lower(),
        "ident": ident,
        "css": keyframes.wave_css(),
        "wave_a": keyframes.wave_path(base=79, amplitude=4, phase=0.0, height=HEIGHTS["header"]),
        "wave_b": keyframes.wave_path(base=82, amplitude=3, phase=2.1, height=HEIGHTS["header"]),
        "right": WIDTH - PAD,
    }
    return Panel(
        "header", "header.svg.j2", HEIGHTS["header"], f"{ident.validator}, block validated", desc, context
    )


def chain_panel(view: ChainView, theme: Theme) -> Panel:
    blocks = view.blocks
    head = blocks[-1]
    sealed = [_block_context(b, i) for i, b in enumerate(blocks[:-1])]
    sealed[0]["oldest"] = True
    head_ctx = _block_context(head, len(blocks) - 1)
    head_ctx["ticks"] = [_junk_hash(head, k) for k in range(keyframes.TICK_ROWS)]
    pending_x = PAD + len(blocks) * PITCH
    css = keyframes.chain_css(head_cells=len(head.txs), pitch=PITCH)
    context: dict[str, Any] = {
        "t": theme,
        "css": css,
        "sealed": sealed,
        "head": head_ctx,
        "pending": {"x": pending_x, "y": BLOCK_Y, "w": BLOCK_W, "h": BLOCK_H, "height": head.height + 1},
        "row_clip_w": pending_x - 4,
        "block_y": BLOCK_Y,
        "block_w": BLOCK_W,
        "block_h": BLOCK_H,
        "head_label": f"head #{head.height} {head.short_hash}",
        "right": WIDTH - PAD,
        "strip": _strip(view, theme),
        "footer": (
            f"{view.total_txs} txs in {view.chain_days} days · streak {view.streaks.current}"
            f" · longest {view.streaks.longest}"
        ),
        "latest": _latest_label(view),
        "footer_y": HEIGHTS["chain"] - 14,
    }
    desc = (
        f"Block explorer of the last {len(blocks)} days. Head block {head.height}, hash {head.short_hash}, "
        f"{head.tx_count} transactions on {head.day.isoformat()}. {context['footer']}."
    )
    return Panel(
        "chain",
        "chain.svg.j2",
        HEIGHTS["chain"],
        "Proof of work: commit history as a block explorer",
        desc,
        context,
    )


def _block_context(block: Block, slot: int) -> dict[str, Any]:
    x = PAD + slot * PITCH
    cells = [
        {
            "x": x + 10 + (i % CELL_COLS) * CELL_STEP,
            "y": BLOCK_Y + 86 + (i // CELL_COLS) * CELL_STEP,
            "i": i,
        }
        for i in range(len(block.txs))
    ]
    return {
        "x": x,
        "y": BLOCK_Y,
        "tx": x + 10,
        "right": x + BLOCK_W - 10,
        "height": block.height,
        "date": block.day.strftime("%m-%d"),
        "hash": block.short_hash,
        "count": block.tx_count,
        "overflow": block.overflow,
        "empty": block.tx_count == 0,
        "cells": cells,
        "oldest": False,
    }


def _junk_hash(block: Block, k: int) -> str:
    """Deterministic stand-in digits the seal ticker steps through before landing on the real prefix."""
    return hashlib.sha256(f"{block.hash}:{k}".encode()).hexdigest()[:4]


def _strip(view: ChainView, theme: Theme) -> dict[str, Any]:
    weeks = view.weeks
    top_total = max((w.total for w in weeks), default=0)
    pitch = (WIDTH - 2 * PAD + 4) / len(weeks)
    bottom = HEIGHTS["chain"] - 38
    bars = []
    for i, week in enumerate(weeks):
        height = 2 if top_total == 0 else max(2, round(24 * week.total / top_total))
        bars.append(
            {
                "x": round(PAD + i * pitch, 1),
                "y": bottom - height,
                "w": round(pitch - 4, 1),
                "h": height,
                "current": week.is_current,
            }
        )
    return {"bars": bars, "bottom": bottom}


def _latest_label(view: ChainView) -> str:
    for block in reversed(view.blocks):
        for tx in block.txs:
            if tx.label is not None:
                return _clip(f"last public tx  {tx.label}", _MAX_LABEL)
    return ""


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def stack_panel(view: ChainView, content: ProfileContent, theme: Theme) -> Panel:
    panel_name = "stack"
    rows = []
    for i, row in enumerate(content.stack.rows):
        if len(row.key) > _MAX_KEY:
            detail = f"stack key {row.key!r} is longer than {_MAX_KEY} characters"
            raise RenderError(panel_name, detail)
        rows.append(
            {
                "y": 44 + i * 18,
                "key": row.key,
                "value": row.value,
                "lead_x2": 110,
                "lead_x1": round(PAD + len(row.key) * CHAR_W + 6),
            }
        )
    stats = view.stats
    items = [
        ("repos", str(stats.public_repos)),
        ("contributions (1y)", str(stats.contributions)),
        ("PRs (1y)", str(stats.pull_requests)),
        ("streak", str(view.streaks.current)),
        ("longest", str(view.streaks.longest)),
    ]
    cursor = float(PAD)
    placed = []
    for label, value in items:
        placed.append(
            {
                "x": round(cursor),
                "label": label,
                "value": value,
                "vx": round(cursor + (len(label) + 1) * CHAR_W),
            }
        )
        cursor += (len(label) + 1 + len(value)) * CHAR_W + 28
    palette = [theme.primary, theme.ring, theme.purple, theme.accent, theme.muted]
    languages = content.stack.languages
    seg = (WIDTH - 2 * PAD - GAP * (len(languages) - 1)) / len(languages)
    bar = [
        {
            "x": round(PAD + i * (seg + GAP), 1),
            "w": round(seg, 1),
            "name": name,
            "color": palette[i % len(palette)],
        }
        for i, name in enumerate(languages)
    ]
    desc = (
        "Stack: "
        + "; ".join(f"{r.key} {r.value}" for r in content.stack.rows)
        + f". {stats.public_repos} public repositories, {stats.contributions} contributions and {stats.pull_requests} "
        f"pull requests in the last year. Languages: {', '.join(languages)}."
    )
    context: dict[str, Any] = {"t": theme, "rows": rows, "stats": placed, "bar": bar}
    return Panel("stack", "stack.svg.j2", HEIGHTS["stack"], "What I build with", desc, context)


def career_panel(content: ProfileContent, theme: Theme) -> Panel:
    n = len(content.career)
    link = 24
    width = (WIDTH - 2 * PAD - link * (n - 1)) / n
    blocks = [
        {
            "i": i,
            "x": round(PAD + i * (width + link), 1),
            "w": round(width, 1),
            "company": b.company,
            "role": b.role,
            "years": b.years,
            "years_x": round(PAD + i * (width + link) + width - 12, 1),
            "conn_x1": round(PAD + i * (width + link) + width, 1),
            "conn_x2": round(PAD + (i + 1) * (width + link), 1),
            "last": i == n - 1,
        }
        for i, b in enumerate(content.career)
    ]
    desc = "Previous blocks: " + "; ".join(f"{b.company}, {b.role}, {b.years}" for b in content.career) + "."
    context = {"t": theme, "blocks": blocks, "css": keyframes.career_css(n), "block_y": 12, "block_h": 52}
    return Panel("career", "career.svg.j2", HEIGHTS["career"], "Where I have been", desc, context)


def next_panel(content: ProfileContent, theme: Theme) -> Panel:
    nxt = content.next_block
    buttons = []
    cursor = float(WIDTH - PAD)
    for link in reversed(nxt.links):
        w = round(len(link.label) * CHAR_W + 28)
        cursor -= w
        buttons.append({"x": round(cursor), "w": w, "label": link.label})
        cursor -= 12
    buttons.reverse()
    context: dict[str, Any] = {
        "t": theme,
        "headline": nxt.headline,
        "mempool": _clip(f"mempool: {nxt.mempool}", 64),
        "cursor_x": round(PAD + len(nxt.headline) * 12 + 6),
        "buttons": buttons,
        "css": keyframes.cursor_css(),
    }
    desc = f"Next block: {nxt.headline}. Mempool: {nxt.mempool}. Links: {', '.join(link.label for link in nxt.links)}."
    return Panel("next", "next.svg.j2", HEIGHTS["next"], "Where I am headed", desc, context)
