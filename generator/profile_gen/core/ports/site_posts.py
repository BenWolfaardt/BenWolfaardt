"""Port: the newest projects, blog posts and talks on the website."""

from __future__ import annotations

from typing import Protocol

from profile_gen.core.models.site_post import SitePost


class SitePostsPort(Protocol):
    """Reads what the website lists.

    Guarantees: only project, blog and talk pages, each with a non-empty title and an absolute URL.
    Ordering: most recently published first.
    Concurrency: not thread-safe.
    """

    def latest(self, limit: int) -> list[SitePost]:
        """Return at most `limit` posts.

        Raises:
            SiteUnavailable: on any HTTP, network or parse failure.
        """
        ...
