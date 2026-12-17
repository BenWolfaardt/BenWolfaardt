"""Geometry and wording for each panel. Templates only loop and print what is computed here."""

from __future__ import annotations

import hashlib
import math

from dataclasses import dataclass
from typing import Any

from profile_gen.adapters.render import icons, keyframes
from profile_gen.core.exceptions import RenderError
from profile_gen.core.models.block import Block
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent
from profile_gen.core.models.site_post import SitePost
from profile_gen.core.models.theme import Theme


WIDTH = 880
PAD = 24
CHAR_W = 7.2
"""Advance of one 12px monospace character. Layouts leave slack because the real font varies."""

HEIGHTS = {"header": 88, "chain": 284, "stack": 142, "career": 132, "next": 64, "recent": 84}

BLOCK_W = 93
BLOCK_H = 156
GAP = 12
PITCH = BLOCK_W + GAP
CHAIN_PAD = 26
BLOCK_Y = 50
CELL = 9
CELL_STEP = 12
CELL_COLS = 6
MAX_CELLS = 24
LINK_W = 204
LINK_INSET = 12
RECENT_BODY_W = (285, 285, 285)
"""Drawn width of each recent-content tile. The second and third sit `LINK_INSET` right of their slot."""
RECENT_TOP = 8
BANNER_W = 200
BANNER_H = 44
BANNER_LABEL = "latest from the site"
_RECENT_TITLE_MAX = 33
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
    width: int = WIDTH
    inset: int = 0
    """Transparent pixels on the left, so a tile in a row of images keeps a gap from its neighbour."""
    gap_top: int = 0
    """Transparent pixels above, so a row of tiles keeps a gap from the row above."""


def header_panel(content: ProfileContent, theme: Theme) -> Panel:
    ident = content.identity
    desc = (
        f"Block validated. Validator {ident.validator}. {ident.role}, "
        f"{ident.focus} focus. {ident.origin} to {ident.home}. In crypto since {ident.in_crypto_since}."
    )
    context: dict[str, Any] = {
        "t": theme,
        "ident": ident,
        "css": keyframes.wave_css() + keyframes.live_css(),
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
    busiest = max(b.tx_count for b in blocks)
    sealed = [_block_context(b, i, busiest) for i, b in enumerate(blocks[:-1])]
    head_ctx = _block_context(head, len(blocks) - 1, busiest)
    head_ctx["ticks"] = [_junk_hash(head, k) for k in range(keyframes.TICK_ROWS)]
    pending_x = CHAIN_PAD + len(blocks) * PITCH
    strip = _strip(view)
    previous = blocks[-2] if len(blocks) > 1 else head
    css = keyframes.chain_css(
        head_cells=len(head_ctx["cells"]),
        pitch=PITCH,
        strip_pitch=strip["pitch"],
        colors=keyframes.ChainColors(
            hot=theme.accent,
            cell=theme.cell,
            hash_final=theme.border if head.tx_count == 0 else theme.primary,
        ),
    )
    footer_parts = [
        (str(view.total_txs), "txs in"),
        (str(view.chain_days), "days · streak"),
        (str(view.streaks.current), "· longest"),
        (str(view.streaks.longest), ""),
    ]
    footer = " ".join(f"{value} {label}".strip() for value, label in footer_parts)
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
        "link_y": BLOCK_Y + 34,
        "gap": GAP,
        "head_label": f"head #{head.height} {head.short_hash}",
        "previous_head_label": f"head #{previous.height} {previous.short_hash}",
        "left": PAD,
        "right": WIDTH - PAD,
        "strip": strip,
        "footer_parts": footer_parts,
        "latest": _latest_label(view),
        "footer_y": HEIGHTS["chain"] - 12,
    }
    desc = (
        f"Block explorer of the last {len(blocks)} days. Head block {head.height}, hash {head.short_hash}, "
        f"{head.tx_count} transactions on {head.day.isoformat()}. {footer}."
    )
    return Panel(
        "chain",
        "chain.svg.j2",
        HEIGHTS["chain"],
        "Proof of work: commit history as a block explorer",
        desc,
        context,
    )


def cell_count(tx_count: int, busiest: int) -> int:
    """Cells drawn for a block. The busiest block in view fills `MAX_CELLS` and the rest scale to it,
    rounded up so a quiet day never vanishes."""
    if tx_count <= 0 or busiest <= 0:
        return 0
    return math.ceil(tx_count / busiest * MAX_CELLS)


def _block_context(block: Block, slot: int, busiest: int) -> dict[str, Any]:
    x = CHAIN_PAD + slot * PITCH
    count = cell_count(block.tx_count, busiest)
    cells = [
        {
            "x": x + 11 + (i % CELL_COLS) * CELL_STEP,
            "y": BLOCK_Y + 98 + (i // CELL_COLS) * CELL_STEP,
            "i": i,
            "last": i == count - 1,
        }
        for i in range(count)
    ]
    return {
        "x": x,
        "y": BLOCK_Y,
        "tx": x + 11,
        "slot": slot,
        "link_x1": x - GAP,
        "link_x2": x,
        "height": block.height,
        "date": block.day.strftime("%m-%d"),
        "hash": block.short_hash,
        "count": block.tx_count,
        "empty": block.tx_count == 0,
        "cells": cells,
    }


def _junk_hash(block: Block, k: int) -> str:
    """Deterministic stand-in digits the seal ticker steps through before landing on the real prefix."""
    return hashlib.sha256(f"{block.hash}:{k}".encode()).hexdigest()[:4]


def _strip(view: ChainView) -> dict[str, Any]:
    columns = view.strip
    top_total = max((c.total for c in columns), default=0)
    span = WIDTH - 2 * PAD
    pitch = span / len(columns)
    bottom = HEIGHTS["chain"] - 38
    bars = []
    for i, column in enumerate(columns):
        height = 2 if top_total == 0 else max(2, round(24 * column.total / top_total))
        bars.append(
            {
                "x": round(PAD + i * pitch, 1),
                "y": bottom - height,
                "w": round(pitch - 2, 1),
                "h": height,
                "current": column.is_current,
            }
        )
    new_bar = {"x": round(PAD + len(columns) * pitch, 1), "y": bottom - 2, "w": round(pitch - 2, 1), "h": 2}
    return {
        "bars": bars,
        "new_bar": new_bar,
        "bottom": bottom,
        "pitch": round(pitch, 2),
        "clip_x": PAD,
        "clip_w": round(len(columns) * pitch),
        "clip_y": bottom - 26,
        "clip_h": 28,
    }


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
                "y": 54 + i * 18,
                "key": row.key,
                "value": row.value,
                "lead_x2": 118,
                "lead_x1": round(PAD + len(row.key) * CHAR_W + 6),
            }
        )
    stats = view.stats
    items = [
        ("repos", str(stats.public_repos), False),
        ("contributions (1y)", str(stats.contributions), False),
        ("streak", str(view.streaks.current), True),
        ("longest", str(view.streaks.longest), False),
    ]
    cursor = float(PAD)
    placed = []
    for label, value, hot in items:
        placed.append(
            {
                "x": round(cursor),
                "label": label,
                "value": value,
                "vx": round(cursor + (len(label) + 1) * CHAR_W),
                "hot": hot,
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
        + f". {stats.public_repos} public repositories and {stats.contributions} contributions in the last "
        f"year. Languages: {', '.join(languages)}."
    )
    context: dict[str, Any] = {"t": theme, "rows": rows, "stats": placed, "bar": bar, "left": PAD}
    return Panel("stack", "stack.svg.j2", HEIGHTS["stack"], "What I build with", desc, context)


def _icon(panel: str, name: str, x: float, y: float, size: float, color: str) -> dict[str, Any]:
    return {
        "d": icons.icon_path(panel, name),
        "x": round(x, 1),
        "y": round(y, 1),
        "size": size,
        "color": color,
    }


def career_panel(content: ProfileContent, theme: Theme) -> Panel:
    n = len(content.career)
    slots = n + 1
    column = (WIDTH - 2 * PAD) / slots
    node = 46
    top = 18
    centre_y = top + node / 2
    nodes = []
    for i, role in enumerate(content.career):
        cx = PAD + (i + 0.5) * column
        nodes.append(
            {
                "i": i,
                "cx": round(cx, 1),
                "x": round(cx - node / 2, 1),
                "company": role.company,
                "role": role.role,
                "years": role.years,
                "icon": _icon("career", role.icon, cx - 12, centre_y - 12, 24, theme.primary),
                "conn_x1": round(cx + node / 2 + 10, 1),
                "conn_x2": round(cx + column - node / 2 - 10, 1),
            }
        )
    pending_cx = PAD + (n + 0.5) * column
    pending = {
        "cx": round(pending_cx, 1),
        "x": round(pending_cx - node / 2, 1),
        "title": content.career_next.title,
        "icon": _icon("career", content.career_next.icon, pending_cx - 12, centre_y - 12, 24, theme.primary),
    }
    desc = (
        "Previous roles: "
        + "; ".join(f"{b.company}, {b.role}, {b.years}" for b in content.career)
        + f". Heading toward: {content.career_next.title}."
    )
    context = {
        "t": theme,
        "nodes": nodes,
        "pending": pending,
        "css": keyframes.career_css(n),
        "top": top,
        "node": node,
        "centre_y": centre_y,
        "text_y": top + node + 24,
    }
    return Panel("career", "career.svg.j2", HEIGHTS["career"], "Where I have been", desc, context)


def next_panels(content: ProfileContent, theme: Theme) -> list[Panel]:
    """The ask card, then one tile per link. Each tile is its own image so the README can link it."""
    nxt = content.next_block
    card_w = WIDTH - LINK_W * len(nxt.links)
    first, second = _two_lines(nxt.ask)
    card_context: dict[str, Any] = {
        "t": theme,
        "ask": nxt.ask,
        "first": first,
        "second": second,
        "css": keyframes.nudge_css(),
        "left": PAD,
        "mid": HEIGHTS["next"] / 2,
        "arrow_x": card_w - PAD,
    }
    panels = [Panel("next", "next.svg.j2", HEIGHTS["next"], "Ask me", nxt.ask, card_context, width=card_w)]
    for link in nxt.links:
        body = LINK_W - LINK_INSET
        content_w = 16 + 8 + len(link.label) * CHAR_W
        start = LINK_INSET + (body - content_w) / 2
        tone = theme.accent if link.tone == "accent" else theme.primary
        context = {
            "t": theme,
            "tone": tone,
            "label": link.label,
            "text_x": round(start + 24, 1),
            "icon": _icon(f"link-{link.name}", link.icon, start, HEIGHTS["next"] / 2 - 8, 16, tone),
            "body": body,
            "mid": HEIGHTS["next"] / 2,
        }
        panels.append(
            Panel(
                f"link-{link.name}",
                "link.svg.j2",
                HEIGHTS["next"],
                link.label,
                f"Link: {link.label}",
                context,
                width=LINK_W,
                inset=LINK_INSET,
            )
        )
    return panels


def _two_lines(text: str) -> tuple[str, str]:
    """Split at the space nearest the middle, so a long ask fits a narrow card."""
    words = text.split()
    best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return " ".join(words[:best]), " ".join(words[best:])


def recent_panels(posts: tuple[SitePost, ...], theme: Theme) -> list[Panel]:
    """A small banner saying what the row is, then one tile per post. Each is its own image so the README can link it."""
    if not posts:
        return []
    colors = {"project": theme.primary, "blog": theme.ring, "talk": theme.purple}
    icon_names = {"project": "folder-simple", "blog": "article", "talk": "microphone-stage"}
    built = [_banner(theme)]
    for i, post in enumerate(posts):
        inset = 0 if i == 0 else LINK_INSET
        body = RECENT_BODY_W[i]
        color = colors[post.kind]
        title = _clip(post.title, _RECENT_TITLE_MAX)
        context = {
            "t": theme,
            "tone": color,
            "kind": post.kind,
            "heading": title,
            "body": body,
            "left": inset + 18,
            "kind_y": 35,
            "title_y": 61,
            "icon": _icon(f"recent-{i + 1}", icon_names[post.kind], inset + 18, 26, 14, color),
            "kind_x": inset + 38,
        }
        built.append(
            Panel(
                f"recent-{i + 1}",
                "recent.svg.j2",
                HEIGHTS["recent"],
                post.title,
                f"Latest {post.kind}: {post.title}",
                context,
                width=inset + body,
                inset=inset,
                gap_top=RECENT_TOP,
            )
        )
    return built


def _banner(theme: Theme) -> Panel:
    """The same pill as a link tile, so the row reads as a section of the website."""
    content_w = 16 + 8 + len(BANNER_LABEL) * CHAR_W
    start = (BANNER_W - content_w) / 2
    context = {
        "t": theme,
        "tone": theme.primary,
        "label": BANNER_LABEL,
        "text_x": round(start + 24, 1),
        "icon": _icon("recent-head", "arrow-up-right", start, BANNER_H / 2 - 8, 16, theme.primary),
        "body": BANNER_W,
        "mid": BANNER_H / 2,
    }
    return Panel(
        "recent-head",
        "link.svg.j2",
        BANNER_H,
        BANNER_LABEL,
        "Latest from my website",
        context,
        width=BANNER_W,
    )
