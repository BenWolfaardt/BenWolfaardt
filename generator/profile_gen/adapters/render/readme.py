"""The README block that links the recent-content tiles. Only the block between the markers is rewritten."""

from __future__ import annotations

import math

from html import escape

from profile_gen.adapters.render.panels import BANNER_W, LINK_INSET, RECENT_BODY_W, WIDTH
from profile_gen.core.exceptions import RenderError
from profile_gen.core.models.site_post import SitePost


START_MARKER = "<!-- recent:start -->"
END_MARKER = "<!-- recent:end -->"
UTM = "utm_source=github-readme"
SITE_URL = "https://benwolfaardt.com"


def recent_block(posts: tuple[SitePost, ...]) -> str:
    """The banner, then the tiles on one line, because whitespace between inline images becomes a visible gap."""
    tiles = []
    for i, post in enumerate(posts):
        drawn = RECENT_BODY_W[i] + (0 if i == 0 else LINK_INSET)
        percent = math.floor(drawn / WIDTH * 1000) / 10
        alt = escape(f"Latest {post.kind}: {post.title}", quote=True)
        href = escape(f"{post.url}?{UTM}", quote=True)
        tiles.append(
            f'<a href="{href}"><img src="assets/recent-{i + 1}.svg" alt="{alt}" width="{percent}%"></a>'
        )
    banner = (
        f'<a href="{SITE_URL}/?{UTM}"><img src="assets/recent-head.svg" alt="Latest from my website" '
        f'width="{math.floor(BANNER_W / WIDTH * 1000) / 10}%"></a>'
    )
    return f"{banner}\n\n{''.join(tiles)}"


def splice_recent(readme: str, block: str) -> str:
    """Replace what sits between the markers. Raises `RenderError` when the markers are missing."""
    start, end = readme.find(START_MARKER), readme.find(END_MARKER)
    if start == -1 or end == -1 or end < start:
        panel = "README"
        detail = f"needs {START_MARKER} and {END_MARKER} around the recent-content tiles"
        raise RenderError(panel, detail)
    return f"{readme[: start + len(START_MARKER)]}\n{block}\n{readme[end:]}"
