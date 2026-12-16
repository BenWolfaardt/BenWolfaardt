"""Secrets, read from the environment or a `.env` file. Never from YAML."""

from __future__ import annotations

from pathlib import Path

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from profile_gen.core.exceptions import ConfigError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True, extra="ignore", frozen=True)

    profile_token: SecretStr
    """GitHub PAT with `read:user`. Unwrapped only where the GitHub adapters are built."""


def load_settings(env_file: Path | None = Path(".env")) -> Settings:
    """Raises `ConfigError` naming the missing or invalid setting."""
    try:
        return Settings(_env_file=env_file)  # type: ignore[call-arg]
    except ValidationError as exc:
        source = "environment"
        raise ConfigError(source, str(exc)) from exc
