"""A project, blog post or talk published on the website."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class SitePost:
    kind: str
    """`project`, `blog` or `talk`, the first segment of the page's path."""
    title: str
    url: str
    """Absolute, without a query string."""
    modified: date
    """When the page went up, or its sitemap edit date where no publish date is known."""
