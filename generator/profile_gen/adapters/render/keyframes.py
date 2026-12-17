"""CSS keyframes shared by the panels. Every loop is plain CSS, so no scripting ever runs in an image."""

from __future__ import annotations

import math

from dataclasses import dataclass


LOOP_SECONDS = 14.0
FADE_SECONDS = 0.8
FILL_START = 0.9
FILL_END = 5.7
TICK_START = 6.0
TICK_STEP = 0.3
TICK_ROWS = 5
SEAL_AT = TICK_START + TICK_STEP * TICK_ROWS
SLIDE_START = 9.0
SLIDE_END = 10.2
OLDEST_GONE = 9.7
PENDING_FROM = 10.0
PENDING_TO = 10.6
WAVE_SECONDS = 12
CAREER_STEP = 0.6
_EPS = 0.01


def pct(seconds: float) -> str:
    """A point on the 14s chain loop as a keyframe percentage."""
    return f"{seconds / LOOP_SECONDS * 100:.2f}%"


def _hold(start: float, end: float, inside: str, outside: str) -> str:
    """Opacity (or any one declaration) that is `inside` from start to end and `outside` elsewhere."""
    a, b = pct(start), pct(end)
    return f"0%,{_before(a)}{{{outside}}}{a},{_before(b)}{{{inside}}}{b},100%{{{outside}}}"


def _before(percent: str) -> str:
    return f"{max(float(percent[:-1]) - _EPS, 0):.2f}%"


@dataclass(frozen=True, slots=True)
class ChainColors:
    hot: str
    """Pink while a block is being built and its hash is finalising."""
    cell: str
    """The resting colour of a transaction cell and a strip bar."""
    hash_final: str
    """The resting colour of the head's hash once it has shifted into the chain."""


def chain_css(*, head_cells: int, pitch: int, strip_pitch: float, colors: ChainColors) -> str:
    """Resting state is the sealed chain with a filled, blue head. Motion starts from the empty head, builds
    it in pink, finalises the hash in pink, then slides the row and the year strip by one and turns the head
    blue. It fades out and back in so the reset has no visible jump."""
    rules = [
        ".a{animation-duration:14s;animation-iteration-count:infinite;animation-timing-function:linear}",
        ".row-wrap{animation-name:rowwrap}",
        ".row{animation-name:slide;animation-timing-function:ease-in-out}",
        ".strip{animation-name:stripslide;animation-timing-function:ease-in-out}",
        ".oldest{animation-name:oldest}",
        ".pending{opacity:0;animation-name:pending}",
        ".cursor{animation:blink 1s steps(1) infinite}",
        ".pend{opacity:0;animation-name:pend}",
        ".pre{opacity:0;animation-name:pre}",
        ".real{animation-name:real}",
        ".tick{opacity:0}",
        ".hlold{opacity:0;animation-name:hlold}",
        ".hlnew{animation-name:hlnew}",
        ".barnow{animation-name:barnow}",
        ".barnew{opacity:0;animation-name:barnew}",
        ".cell{transform-box:fill-box;transform-origin:center;animation-timing-function:ease-out}",
    ]
    rules += [f".tick{k}{{animation-name:tick{k}}}" for k in range(TICK_ROWS)]
    hot, cell, final = colors.hot, colors.cell, colors.hash_final
    rules += [
        f"@keyframes rowwrap{{0%{{opacity:0}}{pct(FADE_SECONDS)}{{opacity:1}}"
        f"{pct(LOOP_SECONDS - FADE_SECONDS)}{{opacity:1}}100%{{opacity:0}}}}",
        f"@keyframes slide{{0%,{pct(SLIDE_START)}{{transform:translateX(0)}}"
        f"{pct(SLIDE_END)},100%{{transform:translateX(-{pitch}px)}}}}",
        f"@keyframes stripslide{{0%,{pct(SLIDE_START)}{{transform:translateX(0)}}"
        f"{pct(SLIDE_END)},100%{{transform:translateX(-{strip_pitch}px)}}}}",
        f"@keyframes oldest{{0%,{pct(SLIDE_START)}{{opacity:1}}{pct(OLDEST_GONE)},100%{{opacity:0}}}}",
        f"@keyframes pending{{0%,{pct(PENDING_FROM)}{{opacity:0}}{pct(PENDING_TO)},100%{{opacity:1}}}}",
        "@keyframes blink{0%{opacity:1}50%{opacity:0}}",
        f"@keyframes pend{{{_hold(0, SEAL_AT, 'opacity:1', 'opacity:0')}}}",
        f"@keyframes pre{{{_hold(0, TICK_START, 'opacity:1', 'opacity:0')}}}",
        f"@keyframes real{{0%,{_before(pct(SEAL_AT))}{{opacity:0;fill:{hot}}}"
        f"{pct(SEAL_AT)},{pct(SLIDE_START)}{{opacity:1;fill:{hot}}}"
        f"{pct(SLIDE_END)}{{opacity:1;fill:{final}}}"
        f"{_before('100%')}{{opacity:1;fill:{final}}}100%{{opacity:0;fill:{final}}}}}",
        f"@keyframes hlold{{{_hold(0, SLIDE_START, 'opacity:1', 'opacity:0')}}}",
        f"@keyframes hlnew{{{_hold(SLIDE_START, LOOP_SECONDS, 'opacity:1', 'opacity:0')}}}",
        f"@keyframes barnow{{0%,{pct(SLIDE_START)}{{fill:{hot};fill-opacity:1}}"
        f"{pct(SLIDE_END)},100%{{fill:{cell};fill-opacity:.55}}}}",
        f"@keyframes barnew{{0%,{pct(SLIDE_START)}{{opacity:0}}{pct(SLIDE_END)},100%{{opacity:1}}}}",
    ]
    for k in range(TICK_ROWS):
        start = TICK_START + TICK_STEP * k
        rules.append(f"@keyframes tick{k}{{{_hold(start, start + TICK_STEP, 'opacity:1', 'opacity:0')}}}")
    rules += _cell_keyframes(head_cells, hot, cell)
    return "\n".join(rules)


def cell_delay(index: int, total: int) -> float:
    """Seconds into the loop when head cell `index` of `total` appears."""
    return FILL_START + index * (FILL_END - FILL_START) / max(total, 1)


def _cell_keyframes(total: int, hot: str, cell: str) -> list[str]:
    rules = []
    for i in range(total):
        start = cell_delay(i, total)
        rules.append(
            f".cell{i}{{animation-name:cell{i}}}"
            f"@keyframes cell{i}{{0%,{pct(start)}{{opacity:0;transform:scale(.3);fill:{hot}}}"
            f"{pct(start + 0.12)}{{opacity:1;transform:scale(1.2);fill:{hot}}}"
            f"{pct(start + 0.25)},{pct(SLIDE_START)}{{opacity:1;transform:scale(1);fill:{hot}}}"
            f"{pct(SLIDE_END)},100%{{opacity:1;transform:scale(1);fill:{cell}}}}}"
        )
    return rules


def wave_css() -> str:
    """Two sine paths a full 880px wide twice over, slid by exactly one width so the loop is seamless."""
    return (
        f".wave{{animation:drift {WAVE_SECONDS}s linear infinite}}"
        "@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-880px)}}"
    )


def wave_path(*, base: float, amplitude: float, phase: float, height: int, width: int = 1760) -> str:
    """A closed sine path filled down to `height`. 220px per period divides 880 exactly."""
    points = []
    for x in range(0, width + 1, 10):
        y = base + amplitude * math.sin(2 * math.pi * x / 220 + phase)
        points.append(f"{x},{y:.1f}")
    return f"M{' L'.join(points)} L{width},{height} L0,{height} Z"


def career_css(blocks: int) -> str:
    """The portfolio's `chain-pulse`: node i lights at i*step, its connector half a step earlier."""
    loop = CAREER_STEP * blocks
    rules = [
        f".blk{{animation:chain-pulse {loop:.1f}s linear infinite}}",
        f".conn{{animation:chain-conn {loop:.1f}s linear infinite}}",
        "@keyframes chain-pulse{0%,22%,100%{stroke-opacity:.45;fill-opacity:.1}8%{stroke-opacity:1;fill-opacity:.3}}",
        "@keyframes chain-conn{0%,30%,100%{opacity:.3}10%{opacity:.9}}",
    ]
    rules += [f".blk{i}{{animation-delay:{i * CAREER_STEP:.1f}s}}" for i in range(blocks)]
    rules += [f".conn{i}{{animation-delay:{(i + 0.5) * CAREER_STEP:.1f}s}}" for i in range(blocks - 1)]
    return "\n".join(rules)


def live_css() -> str:
    """The online dot fades out and back in."""
    return ".live{animation:live 2.4s ease-in-out infinite}@keyframes live{0%,100%{opacity:1}50%{opacity:.2}}"


def nudge_css() -> str:
    """The arrow on the ask card leans toward the tiles."""
    return ".nudge{animation:nudge 1.6s ease-in-out infinite}@keyframes nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}}"
