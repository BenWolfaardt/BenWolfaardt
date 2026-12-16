from __future__ import annotations

import pytest

from profile_gen.core.interactors.check_assets import MAX_SVG_BYTES, find_readme_problems, find_svg_problems


CLEAN = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"><style>text{fill:red}</style><rect/></svg>'
)


def test_a_clean_svg_has_no_problems() -> None:
    assert find_svg_problems("a.svg", CLEAN) == []


@pytest.mark.parametrize(
    ("snippet", "what"),
    [
        ("<script>alert(1)</script>", "script element"),
        ("<foreignObject><p/></foreignObject>", "foreignObject element"),
        ("<style>@import 'x.css';</style>", "@import"),
        ('<a href="https://example.com"><rect/></a>', "link to an http URL"),
        ('<use xlink:href="http://example.com/x.svg#a"/>', "link to an http URL"),
        ('<rect style="fill:url(https://example.com/p)"/>', "css url() to an http URL"),
        ('<rect onload="x()"/>', "event handler attribute"),
    ],
)
def test_each_forbidden_construct_is_reported(snippet: str, what: str) -> None:
    svg = CLEAN.replace("<rect/>", snippet)

    assert any(what in p for p in find_svg_problems("a.svg", svg))


def test_an_internal_fragment_link_is_allowed() -> None:
    svg = CLEAN.replace("<rect/>", '<rect fill="url(#g)"/><use href="#a"/>')

    assert find_svg_problems("a.svg", svg) == []


def test_an_svg_over_the_budget_is_reported() -> None:
    svg = CLEAN.replace("<rect/>", "<!--" + "x" * MAX_SVG_BYTES + "-->")

    assert any("byte budget" in p for p in find_svg_problems("big.svg", svg))


def test_malformed_xml_is_reported() -> None:
    assert any("not well-formed" in p for p in find_svg_problems("a.svg", "<svg><rect></svg>"))


ASSETS = {"assets/chain.svg", "assets/header.svg"}


def test_a_readme_whose_images_resolve_is_clean() -> None:
    readme = '<img src="assets/header.svg" alt="header">\n<img alt="chain" src="assets/chain.svg"/>'

    assert find_readme_problems(readme, ASSETS) == []


def test_a_markdown_image_is_checked_too() -> None:
    assert find_readme_problems("![chain](assets/chain.svg)", ASSETS) == []
    assert any("no such asset" in p for p in find_readme_problems("![x](assets/gone.svg)", ASSETS))


def test_a_missing_asset_is_reported() -> None:
    readme = '<img src="assets/gone.svg" alt="x">'

    assert any("assets/gone.svg: no such asset" in p for p in find_readme_problems(readme, ASSETS))


def test_an_external_image_is_reported() -> None:
    readme = '<img src="https://img.shields.io/badge/x" alt="x">'

    assert any("external image" in p for p in find_readme_problems(readme, ASSETS))


def test_missing_alt_text_is_reported() -> None:
    readme = '<img src="assets/header.svg">\n<img src="assets/chain.svg" alt="  ">'

    problems = find_readme_problems(readme, ASSETS)

    assert sum("no alt text" in p for p in problems) == 2


def test_a_readme_without_images_is_reported() -> None:
    assert find_readme_problems("# hello", ASSETS) == ["README embeds no images"]
