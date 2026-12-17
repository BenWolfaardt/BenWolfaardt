from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from profile_gen.adapters.config.loader import load_content
from profile_gen.core.exceptions import ConfigError


REPO_CONFIG = Path(__file__).resolve().parents[3] / "configs" / "profile.yaml"

VALID = """
login: BenWolfaardt
since: 2018-01-12
identity:
  validator: Ben Wolfaardt
  role: Blockchain Lead @ Aeredium
  focus: protocol
  origin: ZA
  home: IT
  in_crypto_since: 2017
stack:
  rows:
    - { key: stack, value: Go }
  languages: [Go]
career:
  - { company: Kima, role: Engineering Lead, years: "2024-26", icon: network }
career_next: { title: Staff, icon: trend-up }
next_block:
  ask: Ask me anything.
  links:
    - { name: site, label: site, url: "https://benwolfaardt.com", icon: arrow-up-right, tone: primary }
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "profile.yaml"
    path.write_text(text)
    return path


def test_valid_file_becomes_core_dataclasses(tmp_path: Path) -> None:
    content = load_content(_write(tmp_path, VALID))

    assert content.login == "BenWolfaardt"
    assert content.since == date(2018, 1, 12)
    assert content.identity.in_crypto_since == 2017
    assert content.stack.rows[0].key == "stack"
    assert content.stack.languages == ("Go",)
    assert content.career[0].company == "Kima"
    assert content.career[0].icon == "network"
    assert content.next_block.ask == "Ask me anything."
    assert content.career_next.title == "Staff"
    assert content.next_block.links[0].url == "https://benwolfaardt.com"
    assert content.next_block.links[0].tone == "primary"


def test_the_committed_profile_loads() -> None:
    content = load_content(REPO_CONFIG)

    assert [c.company for c in content.career] == ["Commercio", "Bitpanda", "Kima", "Aeredium"]


def test_a_link_tone_outside_the_palette_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="tone"):
        load_content(_write(tmp_path, VALID.replace("tone: primary", "tone: green")))


def test_unknown_keys_are_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="identiy"):
        load_content(_write(tmp_path, VALID + "identiy: typo\n"))


def test_missing_keys_name_the_field(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="next_block"):
        load_content(_write(tmp_path, VALID.replace("next_block:", "unused:")))


def test_wrong_types_are_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="since"):
        load_content(_write(tmp_path, VALID.replace("since: 2018-01-12", "since: yesterday")))


def test_a_non_mapping_document_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="mapping"):
        load_content(_write(tmp_path, "- just\n- a list\n"))


def test_malformed_yaml_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match=r"profile\.yaml"):
        load_content(_write(tmp_path, "login: [unclosed\n"))


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match=r"nope\.yaml"):
        load_content(tmp_path / "nope.yaml")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("  languages: [Go]", "  languages: []"),
        (
            "    - { key: stack, value: Go }",
            "    - { key: a, value: Go }\n    - { key: b, value: Go }\n    - { key: c, value: Go }",
        ),
        ("    - { key: stack, value: Go }", "    []"),
        ('  - { company: Kima, role: Engineering Lead, years: "2024-26", icon: network }', "  []"),
    ],
)
def test_empty_collections_are_a_config_error_not_a_crash_in_the_renderer(
    tmp_path: Path, old: str, new: str
) -> None:
    assert old in VALID

    with pytest.raises(ConfigError):
        load_content(_write(tmp_path, VALID.replace(old, new)))
