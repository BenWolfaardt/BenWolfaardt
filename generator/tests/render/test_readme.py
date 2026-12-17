from __future__ import annotations

import re

from pathlib import Path

import pytest

from profile_gen.adapters.render.panels import WIDTH, next_panels, recent_panels
from profile_gen.adapters.render.readme import END_MARKER, START_MARKER, recent_block, splice_recent
from profile_gen.core.exceptions import RenderError
from profile_gen.core.models.profile_content import ProfileContent
from profile_gen.core.models.theme import Theme
from tests.factories import make_posts


README = Path(__file__).resolve().parents[3] / "README.md"


def _percent(tag: str) -> float:
    match = re.search(r'width="([\d.]+)%"', tag)
    assert match is not None, tag
    return float(match.group(1))


class TestRecentBlock:
    def test_every_tile_links_to_its_page_with_the_readme_source_tag(self) -> None:
        block = recent_block(make_posts())

        assert 'href="https://benwolfaardt.com/talk/nk?utm_source=github-readme"' in block
        assert 'href="https://benwolfaardt.com/project/eeg?utm_source=github-readme"' in block
        assert 'src="assets/recent-3.svg"' in block

    def test_the_tiles_sit_on_one_line_with_nothing_between_them(self) -> None:
        tiles = recent_block(make_posts()).split("\n\n")[1]

        assert "\n" not in tiles
        assert "</a><a " in tiles

    def test_a_title_with_quotes_cannot_break_out_of_the_alt_text(self) -> None:
        post = make_posts()[0]
        tricky = type(post)(post.kind, 'A "quoted" <title>', post.url, post.modified)

        block = recent_block((tricky,))

        assert 'alt="Latest talk: A &quot;quoted&quot; &lt;title&gt;"' in block

    def test_the_percent_widths_match_the_drawn_widths_and_fit_the_column(self) -> None:
        theme = Theme()
        drawn = [p.width for p in recent_panels(make_posts(), theme)[1:]]
        percents = [_percent(tag) for tag in recent_block(make_posts()).split("\n\n")[1].split("</a>")[:-1]]

        assert sum(percents) <= 100
        assert all(abs(pc - w / WIDTH * 100) < 0.1 for pc, w in zip(percents, drawn, strict=True))


class TestSplice:
    def test_only_what_is_between_the_markers_changes(self) -> None:
        text = f"before\n{START_MARKER}\nold\n{END_MARKER}\nafter\n"

        assert splice_recent(text, "NEW") == f"before\n{START_MARKER}\nNEW\n{END_MARKER}\nafter\n"

    def test_splicing_twice_is_stable(self) -> None:
        once = splice_recent(f"{START_MARKER}\n{END_MARKER}\n", "NEW")

        assert splice_recent(once, "NEW") == once

    @pytest.mark.parametrize("text", ["nothing", f"{END_MARKER} {START_MARKER}", START_MARKER])
    def test_missing_or_misordered_markers_fail(self, text: str) -> None:
        with pytest.raises(RenderError, match="recent:start"):
            splice_recent(text, "NEW")


def test_the_committed_readme_row_matches_the_drawn_tile_widths(content: ProfileContent) -> None:
    row = next(
        line for line in README.read_text().splitlines() if line.startswith('<img src="assets/next.svg"')
    )
    tags = re.findall(r"<img [^>]*>", row)
    drawn = [p.width for p in next_panels(content, Theme())]

    assert [t.split('src="assets/')[1].split(".svg")[0] for t in tags] == [
        "next",
        "link-mail",
        "link-linkedin",
        "link-site",
    ]
    assert sum(_percent(t) for t in tags) <= 100
    assert all(abs(_percent(t) - w / WIDTH * 100) < 0.1 for t, w in zip(tags, drawn, strict=True))


def test_the_banner_is_its_own_paragraph_above_the_tiles_and_links_to_the_site() -> None:
    banner, tiles = recent_block(make_posts()).split("\n\n")

    assert 'href="https://benwolfaardt.com/?utm_source=github-readme"' in banner
    assert "assets/recent-head.svg" in banner
    assert "recent-head" not in tiles
