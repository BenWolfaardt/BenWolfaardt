from __future__ import annotations

import dataclasses
import re
import xml.etree.ElementTree as ET

from pathlib import Path

import pytest

from profile_gen.adapters.render.panels import HEIGHTS
from profile_gen.adapters.render.svg_writer import AssetWriter, SvgRenderer
from profile_gen.core.exceptions import RenderError
from profile_gen.core.interactors.check_assets import MAX_SVG_BYTES, find_svg_problems
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent, Stack, StackRow
from tests.factories import make_view


PANELS = ["header.svg", "chain.svg", "stack.svg", "career.svg", "next.svg"]


@pytest.fixture
def svgs(view: ChainView, content: ProfileContent) -> dict[str, str]:
    return SvgRenderer().render_all(view, content)


def test_the_five_panels_are_rendered(svgs: dict[str, str]) -> None:
    assert sorted(svgs) == sorted(PANELS)


def test_every_panel_is_880_wide_well_formed_clean_and_under_budget(svgs: dict[str, str]) -> None:
    for name, svg in svgs.items():
        root = ET.fromstring(svg)
        assert root.get("width") == "880", name
        assert find_svg_problems(name, svg) == [], name
        assert len(svg.encode()) < MAX_SVG_BYTES, name


def test_the_stack_fits_one_screen(svgs: dict[str, str]) -> None:
    heights = [int(ET.fromstring(svg).get("height") or 0) for svg in svgs.values()]

    assert sum(heights) <= 640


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
            assert f">{block.tx_count} tx<" in svg

    def test_the_head_is_named_in_the_title_row(self, view: ChainView, svgs: dict[str, str]) -> None:
        head = view.blocks[-1]

        assert f"head #{head.height} {head.short_hash}" in svgs["chain.svg"]

    def test_an_overflowing_block_shows_its_plus_n(self, view: ChainView, svgs: dict[str, str]) -> None:
        overflow = [b.overflow for b in view.blocks if b.overflow]

        assert overflow == [7]
        assert ">+7<" in svgs["chain.svg"]

    def test_an_empty_day_is_drawn_as_an_empty_block(self, svgs: dict[str, str]) -> None:
        assert ">empty<" in svgs["chain.svg"]

    def test_the_head_has_one_animated_cell_and_keyframe_per_transaction(self, svgs: dict[str, str]) -> None:
        svg = svgs["chain.svg"]

        assert len(re.findall(r'class="cell a cell\d+"', svg)) == 7
        assert "@keyframes cell6{" in svg
        assert "@keyframes cell7{" not in svg

    def test_the_seal_ticker_has_five_junk_rows_then_the_real_hash(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        svg = svgs["chain.svg"]

        assert len(re.findall(r'class="a tick tick\d"', svg)) == 5
        assert svg.count('class="a real"') == 1
        assert f">{view.blocks[-1].short_hash}<" in svg

    def test_resting_state_is_the_sealed_chain_with_a_filled_head(self, svgs: dict[str, str]) -> None:
        css = svgs["chain.svg"]

        for hidden in (
            ".pending{opacity:0",
            ".pend{opacity:0",
            ".flash{opacity:0",
            ".pre{opacity:0",
            ".tick{opacity:0",
        ):
            assert hidden in css
        assert ".sealed{opacity:0" not in css
        assert ".real{opacity:0" not in css

    def test_the_loop_fades_out_and_back_in_instead_of_jumping(self, svgs: dict[str, str]) -> None:
        assert (
            "@keyframes rowwrap{0%{opacity:0}5.71%{opacity:1}94.29%{opacity:1}100%{opacity:0}}"
            in svgs["chain.svg"]
        )

    def test_the_footer_counts_the_whole_chain_and_the_streaks(
        self, view: ChainView, svgs: dict[str, str]
    ) -> None:
        text = f"{view.total_txs} txs in {view.chain_days} days · streak {view.streaks.current} · longest {view.streaks.longest}"

        assert text in svgs["chain.svg"]

    def test_the_year_strip_has_53_bars_and_one_is_current(self, svgs: dict[str, str]) -> None:
        bars = re.findall(r'<rect class="bar"[^>]*fill-opacity="([^"]+)"', svgs["chain.svg"])

        assert len(bars) == 53
        assert bars.count("1") == 1

    def test_a_public_commit_label_is_escaped_and_shown(self, svgs: dict[str, str]) -> None:
        assert "last public tx  ef1be4b gasometer: Add chart &amp; legend" in svgs["chain.svg"]

    def test_unlabelled_runs_show_no_label(self, content: ProfileContent) -> None:
        svg = SvgRenderer().render_all(make_view(labelled=False), content)["chain.svg"]

        assert "last public tx" not in svg

    def test_an_empty_head_still_renders(self, content: ProfileContent) -> None:
        svg = SvgRenderer().render_all(make_view(head_count=0), content)["chain.svg"]

        assert ET.fromstring(svg) is not None
        assert "@keyframes cell0{" not in svg


class TestStack:
    def test_rows_stats_and_languages_are_drawn(self, svgs: dict[str, str], content: ProfileContent) -> None:
        svg = svgs["stack.svg"]

        for row in content.stack.rows:
            assert row.value in svg
        for name in content.stack.languages:
            assert f">{name}<" in svg
        for number in (">812<", ">64<", ">35<"):
            assert number in svg

    def test_a_key_too_long_for_its_column_fails_loudly(
        self, view: ChainView, content: ProfileContent
    ) -> None:
        bad = dataclasses.replace(
            content, stack=Stack(rows=(StackRow("a-very-long-key", "x"),), languages=("Go",))
        )

        with pytest.raises(RenderError, match="longer than 8"):
            SvgRenderer().render_all(view, bad)


class TestCareer:
    def test_blocks_are_in_order_and_pulse_in_sequence(self, svgs: dict[str, str]) -> None:
        svg = svgs["career.svg"]

        order = [svg.index(f">{c}<") for c in ("Commercio", "Bitpanda", "Kima", "Aeredium")]
        assert order == sorted(order)
        assert "chain-pulse 2.4s linear infinite" in svg
        assert ".blk3{animation-delay:1.8s}" in svg
        assert ".conn0{animation-delay:0.3s}" in svg


class TestNext:
    def test_headline_mempool_and_links(self, svgs: dict[str, str]) -> None:
        svg = svgs["next.svg"]

        assert ">agents x blockchain<" in svg
        assert "mempool: speaking at &amp; attending blockchain conferences" in svg
        assert ">benwolfaardt.com<" in svg
        assert ">dm@benwolfaardt.com<" in svg


class TestHeader:
    def test_identity_and_waves(self, svgs: dict[str, str]) -> None:
        svg = svgs["header.svg"]

        assert ">Ben Wolfaardt<" in svg
        assert "BLOCK VALIDATED · benwolfaardt" in svg
        assert "ZA → IT" in svg
        assert "in crypto since 2017" in svg
        assert svg.count('class="wave"') == 2


def test_heights_match_the_declared_budget(svgs: dict[str, str]) -> None:
    for name, height in HEIGHTS.items():
        assert ET.fromstring(svgs[f"{name}.svg"]).get("height") == str(height)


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
