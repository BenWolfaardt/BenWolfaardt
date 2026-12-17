"""Contract tests every `SitePostsPort` implementation must pass."""

from __future__ import annotations

from profile_gen.core.ports.site_posts import SitePostsPort


class SitePostsContract:
    """Subclass and override `port` to return an implementation seeded with at least four posts."""

    def port(self) -> SitePostsPort:
        raise NotImplementedError

    def test_posts_come_most_recently_modified_first(self) -> None:
        posts = self.port().latest(10)

        assert [p.modified for p in posts] == sorted((p.modified for p in posts), reverse=True)

    def test_limit_caps_the_result(self) -> None:
        assert len(self.port().latest(3)) == 3

    def test_every_post_has_a_kind_a_title_and_an_absolute_url(self) -> None:
        posts = self.port().latest(10)

        assert all(p.kind in {"project", "blog", "talk"} for p in posts)
        assert all(p.title.strip() for p in posts)
        assert all(p.url.startswith("https://") and "?" not in p.url for p in posts)
