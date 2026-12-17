"""Domain exceptions: one root, every failure a subclass."""

from __future__ import annotations

from datetime import date


class ProfileError(Exception):
    """Root of every failure this tool raises on purpose."""


class ContributionsUnavailable(ProfileError):
    """The contribution calendar could not be read (auth, rate limit or network)."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"contributions unavailable: {reason}")
        self.reason = reason


class CommitsUnavailable(ProfileError):
    """Public commit labels could not be read. Callers degrade to unlabelled transactions."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"public commits unavailable: {reason}")
        self.reason = reason


class SiteUnavailable(ProfileError):
    """The website's page list could not be read. Callers keep the previous tiles."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"site unavailable: {reason}")
        self.reason = reason


class InvalidChainInput(ProfileError):
    """The contribution days cannot form a chain."""

    @classmethod
    def empty(cls) -> InvalidChainInput:
        return cls("no contribution days given")

    @classmethod
    def gap(cls, previous: date, current: date) -> InvalidChainInput:
        return cls(f"days are not one per calendar day in ascending order: {previous} then {current}")

    @classmethod
    def too_short(cls, have: int, need: int) -> InvalidChainInput:
        return cls(f"chain has {have} blocks since the first contribution, need at least {need}")


class ConfigError(ProfileError):
    """The YAML content file or the settings are invalid."""

    def __init__(self, source: str, detail: str) -> None:
        super().__init__(f"invalid config {source}: {detail}")
        self.source = source
        self.detail = detail


class RenderError(ProfileError):
    """A panel could not be rendered or failed its own budget."""

    def __init__(self, panel: str, detail: str) -> None:
        super().__init__(f"cannot render {panel}: {detail}")
        self.panel = panel
        self.detail = detail
