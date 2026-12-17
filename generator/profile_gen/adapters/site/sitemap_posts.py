"""Reads the newest projects, blog posts and talks from the website's sitemap and llms.txt.

The sitemap carries each page's last modification, `llms.txt` carries its title. The site has no feed.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from collections.abc import Mapping
from datetime import date
from urllib.parse import urlparse

import httpx

from profile_gen.core.exceptions import SiteUnavailable
from profile_gen.core.models.site_post import SitePost


SITE_URL = "https://benwolfaardt.com"

_SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
_KINDS = ("project", "blog", "talk")
_TITLE_LINE = re.compile(r"^- \[(?P<title>[^\]]+)\]\((?P<url>[^)\s]+)\)", re.MULTILINE)


class SitemapPostsAdapter:
    """Implements `SitePostsPort`."""

    def __init__(
        self,
        *,
        published: Mapping[str, date] | None = None,
        client: httpx.Client | None = None,
        site_url: str = SITE_URL,
    ) -> None:
        self._published = published or {}
        self._site_url = site_url.rstrip("/")
        self._owns_client = client is None
        self._client = client if client is not None else httpx.Client(timeout=30.0)

    def close(self) -> None:
        """Close the HTTP client, only when this adapter created it."""
        if self._owns_client:
            self._client.close()

    def latest(self, limit: int) -> list[SitePost]:
        pages = _pages(self._get("/sitemap.xml"))
        titles = {m["url"]: m["title"] for m in _TITLE_LINE.finditer(self._get("/llms.txt"))}
        posts = [
            SitePost(
                kind=kind,
                title=titles.get(url, _title_from(url)),
                url=url,
                modified=self._published.get(_slug(url), modified),
            )
            for url, modified in pages
            if (kind := _kind(url)) is not None
        ]
        posts.sort(key=lambda post: post.modified, reverse=True)
        return posts[:limit]

    def _get(self, path: str) -> str:
        try:
            response = self._client.get(f"{self._site_url}{path}")
            response.raise_for_status()
        except httpx.HTTPError as exc:
            reason = f"GET {path}: {type(exc).__name__}"
            raise SiteUnavailable(reason) from exc
        return response.text


def _pages(sitemap: str) -> list[tuple[str, date]]:
    try:
        root = ET.fromstring(sitemap)
        return [
            (
                url.findtext(f"{_SITEMAP_NS}loc", "").strip(),
                date.fromisoformat(url.findtext(f"{_SITEMAP_NS}lastmod", "").strip()[:10]),
            )
            for url in root.iter(f"{_SITEMAP_NS}url")
        ]
    except (ET.ParseError, ValueError) as exc:
        reason = f"sitemap.xml is not readable: {exc}"
        raise SiteUnavailable(reason) from exc


def _kind(url: str) -> str | None:
    segments = urlparse(url).path.strip("/").split("/")
    return segments[0] if len(segments) == 2 and segments[0] in _KINDS and segments[1] else None


def _slug(url: str) -> str:
    return urlparse(url).path.rsplit("/", 1)[-1]


def _title_from(url: str) -> str:
    return _slug(url).replace("-", " ").capitalize()
