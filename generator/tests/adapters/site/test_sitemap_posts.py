from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date

import httpx
import pytest

from profile_gen.adapters.site.sitemap_posts import SitemapPostsAdapter
from profile_gen.core.exceptions import SiteUnavailable
from profile_gen.core.ports.site_posts import SitePostsPort
from tests.adapters.github.http_fakes import client_for
from tests.adapters.site.site_fakes import LLMS, SITEMAP, site_handler
from tests.core.ports.site_posts_contract import SitePostsContract


def _adapter(
    handler: Callable[[httpx.Request], httpx.Response] | None = None,
    published: Mapping[str, date] | None = None,
) -> SitemapPostsAdapter:
    return SitemapPostsAdapter(published=published, client=client_for(handler or site_handler()))


class TestSitemapPostsAdapter(SitePostsContract):
    def port(self) -> SitePostsPort:
        return _adapter()

    def test_only_project_blog_and_talk_pages_are_kept_newest_first(self) -> None:
        posts = _adapter().latest(10)

        assert [(p.kind, p.modified) for p in posts] == [
            ("talk", date(2026, 12, 15)),
            ("talk", date(2026, 12, 12)),
            ("project", date(2026, 12, 10)),
            ("blog", date(2026, 11, 13)),
            ("project", date(2026, 7, 16)),
        ]

    def test_a_known_publish_date_beats_the_edit_date_so_edits_do_not_reorder(self) -> None:
        published = {
            "how-north-korea-tried-to-hack-me": date(2026, 5, 22),
            "eeg-deep-learning": date(2026, 7, 15),
        }

        posts = _adapter(published=published).latest(10)

        assert [p.url.rsplit("/", 1)[-1] for p in posts][:3] == [
            "web3-development-panel",
            "avalanche-c-chain-fees",
            "interactive-zkp",
        ]
        assert posts[0].modified == date(2026, 12, 12)  # not listed, so its sitemap date stands

    def test_titles_come_from_llms_txt_and_fall_back_to_the_slug(self) -> None:
        posts = {p.url.rsplit("/", 1)[-1]: p.title for p in _adapter().latest(10)}

        assert posts["how-north-korea-tried-to-hack-me"] == "How North Korea Tried to Hack Me"
        assert posts["web3-development-panel"] == "Web3 development panel"

    def test_it_reads_both_files_from_the_site(self) -> None:
        seen: list[str] = []

        _adapter(site_handler(seen=seen)).latest(3)

        assert sorted(seen) == ["/llms.txt", "/sitemap.xml"]

    @pytest.mark.parametrize("status", [404, 500, 503])
    def test_an_http_error_is_site_unavailable(self, status: int) -> None:
        with pytest.raises(SiteUnavailable, match=r"sitemap\.xml"):
            _adapter(lambda _: httpx.Response(status)).latest(3)

    def test_a_network_error_is_site_unavailable(self) -> None:
        def down(request: httpx.Request) -> httpx.Response:
            msg = "no route"
            raise httpx.ConnectError(msg, request=request)

        with pytest.raises(SiteUnavailable, match="ConnectError"):
            _adapter(down).latest(3)

    @pytest.mark.parametrize("sitemap", ["not xml", SITEMAP.replace("2026-12-15", "soon")])
    def test_a_sitemap_that_does_not_parse_is_site_unavailable(self, sitemap: str) -> None:
        with pytest.raises(SiteUnavailable, match="not readable"):
            _adapter(site_handler(sitemap=sitemap, llms=LLMS)).latest(3)
