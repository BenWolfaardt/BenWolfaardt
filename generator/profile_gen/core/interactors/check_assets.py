"""Pure checks on generated SVGs and on the README that embeds them. CI and the generator both run them."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from collections.abc import Collection


MAX_SVG_BYTES = 60 * 1024

_FORBIDDEN = {
    "script element": re.compile(r"<\s*script", re.IGNORECASE),
    "foreignObject element": re.compile(r"<\s*foreignObject", re.IGNORECASE),
    "@import": re.compile(r"@import", re.IGNORECASE),
    "link to an http URL": re.compile(r"href\s*=\s*[\"']?\s*https?:", re.IGNORECASE),
    "css url() to an http URL": re.compile(r"url\(\s*[\"']?\s*https?:", re.IGNORECASE),
    "event handler attribute": re.compile(r"\son[a-z]+\s*=", re.IGNORECASE),
}
_IMG_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_ATTR = r"""{name}\s*=\s*(?:"([^"]*)"|'([^']*)')"""
_MARKDOWN_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)")


def find_svg_problems(name: str, svg: str) -> list[str]:
    """Size over budget, forbidden content, or XML that does not parse. Empty means clean."""
    problems = []
    size = len(svg.encode("utf-8"))
    if size > MAX_SVG_BYTES:
        problems.append(f"{name}: {size} bytes is over the {MAX_SVG_BYTES} byte budget")
    problems += [f"{name}: contains {what}" for what, pattern in _FORBIDDEN.items() if pattern.search(svg)]
    try:
        ET.fromstring(svg)
    except ET.ParseError as exc:
        problems.append(f"{name}: not well-formed XML ({exc})")
    return problems


def find_readme_problems(readme: str, existing_assets: Collection[str]) -> list[str]:
    """Every image must have alt text and resolve to a committed asset, never to an external URL."""
    images = [(_attr(tag, "alt"), _attr(tag, "src")) for tag in _IMG_TAG.findall(readme)]
    images += [(alt, src) for alt, src in _MARKDOWN_IMAGE.findall(readme)]
    problems = []
    for alt, src in images:
        if not src:
            problems.append("an image has no src")
        elif src.lower().startswith(("http:", "https:", "//")):
            problems.append(f"{src}: external image, the profile must be self-contained")
        elif src not in existing_assets:
            problems.append(f"{src}: no such asset")
        if not alt.strip():
            problems.append(f"{src or '(no src)'}: image has no alt text")
    if not images:
        problems.append("README embeds no images")
    return problems


def _attr(tag: str, name: str) -> str:
    match = re.search(_ATTR.format(name=name), tag, re.IGNORECASE)
    if match is None:
        return ""
    return match.group(1) if match.group(1) is not None else match.group(2)
