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
    """The page's last modification in the sitemap. The site publishes no separate publish date."""
