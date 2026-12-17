"""Protocols the core needs the outside world to satisfy."""

from profile_gen.core.ports.clock import ClockPort
from profile_gen.core.ports.contributions import ContributionsPort
from profile_gen.core.ports.recent_commits import RecentCommitsPort
from profile_gen.core.ports.site_posts import SitePostsPort
from profile_gen.core.ports.stats import ProfileStatsPort


__all__ = ["ClockPort", "ContributionsPort", "ProfileStatsPort", "RecentCommitsPort", "SitePostsPort"]
