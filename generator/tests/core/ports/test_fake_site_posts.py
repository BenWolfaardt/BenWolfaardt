from __future__ import annotations

from datetime import date

import pytest

from profile_gen.core.exceptions import SiteUnavailable
from profile_gen.core.models.site_post import SitePost
from profile_gen.core.ports.site_posts import SitePostsPort
from tests.core.ports.site_posts_contract import SitePostsContract
from tests.fakes import FakeSitePosts


class TestFakeSitePosts(SitePostsContract):
    def port(self) -> SitePostsPort:
        fake = FakeSitePosts()
        for i, kind in enumerate(("project", "blog", "talk", "talk")):
            fake.seed(
                SitePost(kind, f"Title {i}", f"https://benwolfaardt.com/{kind}/t{i}", date(2026, 12, 1 + i))
            )
        return fake

    def test_failure_is_a_core_exception(self) -> None:
        fake = FakeSitePosts()
        fake.fail_with = "down"

        with pytest.raises(SiteUnavailable, match="down"):
            fake.latest(3)
