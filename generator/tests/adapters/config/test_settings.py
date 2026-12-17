from __future__ import annotations

from pathlib import Path

import pytest

from profile_gen.adapters.config.settings import load_settings
from profile_gen.core.exceptions import ConfigError


def test_token_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROFILE_TOKEN", "ghp_example")

    settings = load_settings(env_file=None)

    assert settings.profile_token.get_secret_value() == "ghp_example"


def test_the_token_never_appears_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROFILE_TOKEN", "ghp_example")

    assert "ghp_example" not in repr(load_settings(env_file=None))


def test_a_missing_token_fails_naming_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PROFILE_TOKEN", raising=False)

    with pytest.raises(ConfigError, match="profile_token"):
        load_settings(env_file=None)


def test_an_empty_token_counts_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROFILE_TOKEN", "")

    with pytest.raises(ConfigError, match="profile_token"):
        load_settings(env_file=None)


def test_the_environment_wins_over_the_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("PROFILE_TOKEN=from_file\n")
    monkeypatch.setenv("PROFILE_TOKEN", "from_env")

    assert load_settings(env_file=env_file).profile_token.get_secret_value() == "from_env"


def test_the_env_file_is_read_when_the_environment_is_silent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("PROFILE_TOKEN=from_file\n")
    monkeypatch.delenv("PROFILE_TOKEN", raising=False)

    assert load_settings(env_file=env_file).profile_token.get_secret_value() == "from_file"
