from __future__ import annotations

import dataclasses
import re
import xml.etree.ElementTree as ET

from html import escape
from pathlib import Path

import pytest

from profile_gen.adapters.render.panels import HEIGHTS, cell_count, chain_panel
from profile_gen.adapters.render.svg_writer import AssetWriter, SvgRenderer
from profile_gen.core.exceptions import RenderError
from profile_gen.core.interactors.check_assets import MAX_SVG_BYTES, find_svg_problems
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent, Stack, StackRow
from profile_gen.core.models.theme import Theme
from tests.factories import make_posts, make_view


LINKS = ("link-mail.svg", "link-linkedin.svg", "link-site.svg")
RECENT = ("recent-1.svg", "recent-2.svg", "recent-3.svg")
PANELS = [
    "header.svg",
    "chain.svg",
    "stack.svg",
    "career.svg",
    "next.svg",
    *LINKS,
    *RECENT,
    "recent-head.svg",
]


@pytest.fixture
def svgs(view: ChainView, content: ProfileContent) -> dict[str, str]:
    return SvgRenderer().render_all(view, content, make_posts())


def test_every_panel_and_link_tile_is_rendered(svgs: dict[str, str]) -> None:
    assert sorted(svgs) == sorted(PANELS)


def test_every_panel_is_well_formed_clean_and_under_budget(svgs: dict[str, str]) -> None:
    for name, svg in svgs.items():
        assert find_svg_problems(name, svg) == [], name
        assert len(svg.encode()) < MAX_SVG_BYTES, name


def test_full_panels_are_880_wide(svgs: dict[str, str]) -> None:
    for name in ("header.svg", "chain.svg", "stack.svg", "career.svg"):
        assert ET.fromstring(svgs[name]).get("width") == "880", name


def test_the_next_row_adds_up_to_one_panel_width(svgs: dict[str, str]) -> None:
    row = ("next.svg", *LINKS)
    widths = [int(ET.fromstring(svgs[n]).get("width") or 0) for n in row]

    assert sum(widths) == 880
    assert {int(ET.fromstring(svgs[n]).get("height") or 0) for n in row} == {HEIGHTS["next"]}


def test_the_recent_row_fits_one_panel_width(svgs: dict[str, str]) -> None:
    widths = [int(ET.fromstring(svgs[n]).get("width") or 0) for n in RECENT]

    assert 870 <= sum(widths) <= 880
    assert {int(ET.fromstring(svgs[n]).get("height") or 0) for n in RECENT} == {HEIGHTS["recent"]}


def test_the_page_fits_roughly_one_screen(svgs: dict[str, str]) -> None:
    stacked = ("header.svg", "chain.svg", "stack.svg", "career.svg", "next.svg")
    heights = [int(ET.fromstring(svgs[n]).get("height") or 0) for n in stacked]

    assert sum(heights) <= 720


def test_rendering_twice_gives_identical_bytes(view: ChainView, content: ProfileContent) -> None:
    assert SvgRenderer().render_all(view, content) == SvgRenderer().render_all(view, content)


def test_every_panel_carries_a_title_a_description_and_a_reduced_motion_block(svgs: dict[str, str]) -> None:
    for name, svg in svgs.items():
        assert "<title" in svg, name
        assert "<desc" in svg, name
        assert "prefers-reduced-motion: reduce" in svg, name


def test_no_panel_uses_a_script_or_an_external_reference(svgs: dict[str, str]) -> None:
    for name, svg in svgs.items():
        assert "http://" not in svg.replace("http://www.w3.org/2000/svg", ""), name
        assert "https://" not in svg, name


class TestChain:
    def test_every_visible_block_shows_its_height_hash_and_count(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]

        for block in view.blocks:
            assert f">#{block.height}<" in svg
            assert f">{block.short_hash}<" in svg
            assert f">{block.tx_count} <tspan" in svg

    def test_the_head_is_named_in_the_title_row(self, view: ChainView, svgs: dict[str, str]) -> None:
        head = view.blocks[-1]

        assert f"head #{head.height} {head.short_hash}" in svgs["chain.svg"]

    def test_the_busiest_block_fills_all_24_cells_and_others_scale_to_it(self, view: ChainView) -> None:
        context = chain_panel(view, Theme()).context
        drawn = [len(b["cells"]) for b in [*context["sealed"], context["head"]]]

        busiest = max(b.tx_count for b in view.blocks)
        assert busiest == 31
        assert drawn == [cell_count(b.tx_count, busiest) for b in view.blocks]
        assert max(drawn) == 24

    def test_no_plus_n_overflow_label_is_drawn(self, svgs: dict[str, str]) -> None:
        assert not re.search(r">\+\d+<", svgs["chain.svg"])

    def test_an_empty_day_is_drawn_as_an_empty_block(self, svgs: dict[str, str]) -> None:
        assert ">empty<" in svgs["chain.svg"]

    def test_the_head_animates_one_cell_per_scaled_cell(self, svgs: dict[str, str]) -> None:
        svg = svgs["chain.svg"]
        expected = cell_count(7, 31)

        assert len(re.findall(r'class="cell a cell\d+"', svg)) == expected
        assert f"@keyframes cell{expected - 1}{{" in svg
        assert f"@keyframes cell{expected}{{" not in svg

    def test_the_seal_ticker_has_five_junk_rows_then_the_real_hash(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]

        assert len(re.findall(r'class="a tick tick\d"', svg)) == 5
        assert svg.count('class="a real"') == 1
        assert f">{view.blocks[-1].short_hash}<" in svg

    def test_resting_state_is_the_sealed_chain_with_a_filled_blue_head(self, svgs: dict[str, str]) -> None:
        svg = svgs["chain.svg"]
        theme = Theme()

        for hidden in (
            ".pending{opacity:0",
            ".pend{opacity:0",
            ".pre{opacity:0",
            ".tick{opacity:0",
            ".hlold{opacity:0",
            ".barnew{opacity:0",
        ):
            assert hidden in svg
        assert ".real{opacity:0" not in svg
        assert re.search(rf'class="a real"[^>]*fill="{theme.primary}"', svg)
        assert all(f'fill="{theme.accent}"' not in m for m in re.findall(r'<rect class="cell a[^>]*>', svg))

    def test_the_head_has_no_border_and_no_flash(self, svgs: dict[str, str]) -> None:
        svg = svgs["chain.svg"]

        assert "sealed" not in svg
        assert "flash" not in svg
        assert 'stroke="#ed6aff"' not in svg

    def test_the_head_is_pink_while_building_and_finalising_then_turns_blue_on_the_shift(
        self, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]
        theme = Theme()

        for keyframe in re.findall(r"@keyframes cell\d+\{[^@]*", svg):
            assert keyframe.count(f"fill:{theme.accent}") == 3
            assert keyframe.count(f"fill:{theme.cell}") == 1
        assert f"opacity:1;transform:scale(1);fill:{theme.cell}}}" in svg
        assert re.search(rf'class="a tick tick0"[^>]*fill="{theme.accent}"', svg)
        assert f"opacity:1;fill:{theme.accent}" in svg
        assert f"opacity:1;fill:{theme.primary}" in svg

    def test_the_head_label_names_the_previous_head_until_the_shift(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]
        previous, head = view.blocks[-2], view.blocks[-1]

        assert re.search(rf'class="a hlold"[^>]*>head #{previous.height} {previous.short_hash}<', svg)
        assert re.search(rf'class="a hlnew"[^>]*>head #{head.height} {head.short_hash}<', svg)

    def test_the_loop_fades_out_and_back_in_instead_of_jumping(self, svgs: dict[str, str]) -> None:
        assert (
            "@keyframes rowwrap{0%{opacity:0}5.71%{opacity:1}94.29%{opacity:1}100%{opacity:0}}"
            in svgs["chain.svg"]
        )

    def test_the_footer_counts_the_whole_chain_and_the_streaks(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]

        for number in (view.total_txs, view.chain_days, view.streaks.current, view.streaks.longest):
            assert f">{number} " in svg or f"{number} <tspan" in svg or f"{number}</text>" in svg
        assert "days · streak" in svg
        assert "· longest" in svg

    def test_the_year_strip_has_60_daily_bars_and_one_is_current(self, svgs: dict[str, str]) -> None:
        bars = re.findall(r'<rect class="(?:a barnow )?bar"[^>]*fill-opacity="([^"]+)"', svgs["chain.svg"])

        assert len(bars) == 60
        assert bars.count("1") == 1

    def test_the_year_strip_shifts_by_one_bar_with_a_new_pink_bar_entering(
        self, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]

        assert re.search(r"@keyframes stripslide\{[^@]*translateX\(-[\d.]+px\)", svg)
        assert svg.count('class="a barnew"') == 1
        assert svg.count('class="a barnow bar"') == 1

    def test_a_public_commit_label_is_escaped_and_shown(self, svgs: dict[str, str]) -> None:
        assert "last public tx  ef1be4b gasometer: Add chart &amp; legend" in svgs["chain.svg"]

    def test_unlabelled_runs_show_no_label(self, content: ProfileContent) -> None:
        svg = SvgRenderer().render_all(make_view(labelled=False), content)["chain.svg"]

        assert "last public tx" not in svg

    def test_an_empty_head_still_renders(self, content: ProfileContent) -> None:
        svg = SvgRenderer().render_all(make_view(head_count=0), content)["chain.svg"]

        assert "@keyframes cell0{" not in svg


class TestStack:
    def test_rows_stats_and_languages_are_drawn(self, svgs: dict[str, str], content: ProfileContent) -> None:
        svg = svgs["stack.svg"]

        for row in content.stack.rows:
            assert row.value in svg
        for name in content.stack.languages:
            assert f">{name}<" in svg
        for number in (">4292<", ">35<"):
            assert number in svg
        assert "PRs" not in svg

    def test_a_key_too_long_for_its_column_fails_loudly(
        self, view: ChainView, content: ProfileContent
    ) -> None:
        bad = dataclasses.replace(
            content, stack=Stack(rows=(StackRow("a-very-long-key", "x"),), languages=("Go",))
        )

        with pytest.raises(RenderError, match="longer than 8"):
            SvgRenderer().render_all(view, bad)


class TestCareer:
    def test_nodes_are_in_order_and_pulse_in_sequence(self, svgs: dict[str, str]) -> None:
        svg = svgs["career.svg"]

        order = [svg.index(f">{c}<") for c in ("Commercio", "Bitpanda", "Kima", "Aeredium")]
        assert order == sorted(order)
        assert "chain-pulse 2.4s linear infinite" in svg
        assert ".blk3{animation-delay:1.8s}" in svg
        assert ".conn0{animation-delay:0.3s}" in svg

    def test_the_line_ends_in_a_dashed_pending_node(
        self, svgs: dict[str, str], content: ProfileContent
    ) -> None:
        svg = svgs["career.svg"]

        assert f">{content.career_next.title}<" in svg
        assert ">pending<" in svg
        assert svg.count('stroke-dasharray="4 3"') == 1
        assert svg.index(">Aeredium<") < svg.index(f">{content.career_next.title}<")

    def test_every_node_and_the_pending_one_is_blue(self, svgs: dict[str, str]) -> None:
        theme = Theme()
        svg = svgs["career.svg"]

        assert theme.accent not in svg
        assert len(re.findall(rf'<rect class="blk blk\d"[^>]*fill="{theme.primary}"', svg)) == 4

    def test_an_unknown_icon_fails_loudly(self, view: ChainView, content: ProfileContent) -> None:
        bad = dataclasses.replace(content, career=(dataclasses.replace(content.career[0], icon="nope"),))

        with pytest.raises(RenderError, match="unknown icon 'nope'"):
            SvgRenderer().render_all(view, bad)

    def test_no_icon_is_fetched(self, svgs: dict[str, str]) -> None:
        assert "<image" not in svgs["career.svg"]


class TestNext:
    def test_the_card_is_only_the_ask_and_an_arrow_toward_the_tiles(
        self, svgs: dict[str, str], content: ProfileContent
    ) -> None:
        svg = svgs["next.svg"]

        assert f">{escape(content.next_block.ask).replace('&#x27;', '&#39;')}<" in svg
        assert "→" in svg
        assert "mempool" not in svg
        assert "NEXT BLOCK" not in svg

    def test_each_link_is_its_own_tile_with_its_label_and_tone(self, svgs: dict[str, str]) -> None:
        theme = Theme()

        assert ">benwolfaardt.com<" in svgs["link-site.svg"]
        assert theme.primary in svgs["link-site.svg"]
        assert ">in/BenWolfaardt<" in svgs["link-linkedin.svg"]
        assert ">dm@benwolfaardt.com<" in svgs["link-mail.svg"]
        assert theme.accent in svgs["link-mail.svg"]

    def test_a_tile_keeps_a_transparent_gap_on_its_left(self, svgs: dict[str, str]) -> None:
        assert '<rect x="12" y="0" width="192"' in svgs["link-site.svg"]

    def test_the_ask_is_split_over_two_lines_to_fit_the_narrow_card(self, svgs: dict[str, str]) -> None:
        assert ">Ask me whatever<" in svgs["next.svg"]
        assert ">you&#39;re curious about.<" in svgs["next.svg"]


class TestRecent:
    def test_each_tile_shows_its_kind_and_title(self, svgs: dict[str, str]) -> None:
        assert ">TALK<" in svgs["recent-1.svg"]
        assert ">How North Korea Tried to Hack Me<" in svgs["recent-1.svg"]
        assert ">PROJECT<" in svgs["recent-2.svg"]
        assert ">BLOG<" in svgs["recent-3.svg"]

    def test_a_long_title_is_clipped_with_an_ellipsis(self, svgs: dict[str, str]) -> None:
        assert ">What your wallet gets wrong abou…<" in svgs["recent-3.svg"]

    def test_only_the_first_tile_sits_flush_left(self, svgs: dict[str, str]) -> None:
        assert '<rect x="0" y="8" width="285"' in svgs["recent-1.svg"]
        assert '<rect x="12" y="8" width="285"' in svgs["recent-2.svg"]

    def test_no_posts_means_no_tiles(self, view: ChainView, content: ProfileContent) -> None:
        assert not any(n.startswith("recent-") for n in SvgRenderer().render_all(view, content))


class TestHeader:
    def test_identity_and_waves(self, svgs: dict[str, str]) -> None:
        svg = svgs["header.svg"]

        assert ">Ben Wolfaardt<" in svg
        assert ">BLOCK VALIDATED<" in svg
        assert svg.count(f'fill="{Theme().accent}"') == 2
        assert "benwolfaardt" not in svg
        assert svg.count('class="live"') == 1
        assert "@keyframes live{" in svg
        assert "ZA → IT" in svg
        assert "in crypto since 2017" in svg
        assert svg.count('class="wave"') == 2


def test_heights_match_the_declared_budget(svgs: dict[str, str]) -> None:
    for name, height in HEIGHTS.items():
        file = "recent-1.svg" if name == "recent" else f"{name}.svg"
        assert ET.fromstring(svgs[file]).get("height") == str(height)
    assert ET.fromstring(svgs["link-site.svg"]).get("height") == str(HEIGHTS["next"])


class TestAssetWriter:
    def test_writes_then_reports_nothing_changed(self, tmp_path: Path) -> None:
        writer = AssetWriter(tmp_path / "assets")

        assert writer.write({"a.svg": "<svg/>", "b.svg": "<svg/>"}) == ["a.svg", "b.svg"]
        assert writer.write({"a.svg": "<svg/>", "b.svg": "<svg/>"}) == []

    def test_reports_only_the_file_whose_content_changed(self, tmp_path: Path) -> None:
        writer = AssetWriter(tmp_path)
        writer.write({"a.svg": "<svg/>", "b.svg": "<svg/>"})

        assert writer.write({"a.svg": "<svg/>", "b.svg": "<svg x='1'/>"}) == ["b.svg"]
        assert (tmp_path / "b.svg").read_text() == "<svg x='1'/>"


class TestCellCount:
    @pytest.mark.parametrize(
        ("count", "busiest", "expected"),
        [(92, 92, 24), (4, 92, 2), (2, 92, 1), (44, 92, 12), (1, 92, 1), (0, 92, 0), (0, 0, 0), (5, 5, 24)],
    )
    def test_scales_to_the_busiest_block_and_rounds_up(self, count: int, busiest: int, expected: int) -> None:
        assert cell_count(count, busiest) == expected


def test_the_recent_banner_names_the_row(svgs: dict[str, str]) -> None:
    assert ">LATEST FROM BENWOLFAARDT.COM<" in svgs["recent-head.svg"]
    assert ET.fromstring(svgs["recent-head.svg"]).get("height") == "40"
    assert ET.fromstring(svgs["recent-head.svg"]).get("width") == "880"
