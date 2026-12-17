from __future__ import annotations

import logging

from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest

from profile_gen.adapters.github import GitHubGraphqlAdapter, GitHubPublicCommitsAdapter
from profile_gen.adapters.site import SitemapPostsAdapter
from profile_gen.controllers import cli
from tests.adapters.github.http_fakes import calendar_payload, client_for, fixture, graphql_variables
from tests.adapters.site.site_fakes import site_handler
from tests.fakes import FakeClock


TODAY = date(2026, 12, 16)
CONFIG = Path(__file__).resolve().parents[2] / "configs" / "profile.yaml"


def _github(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/events/public"):
        return httpx.Response(200, json=[])
    variables = graphql_variables(request)
    if "contributionDays" in request.content.decode():
        start = date.fromisoformat(variables["from"][:10])
        end = date.fromisoformat(variables["to"][:10])
        counts = {start + timedelta(days=i): 1 + i % 4 for i in range((end - start).days + 1)}
        return httpx.Response(200, json=calendar_payload(counts, start, end))
    return httpx.Response(200, json=fixture("stats.json"))


@pytest.fixture
def wired(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROFILE_TOKEN", "ghp_example")
    monkeypatch.setattr(cli, "SystemClock", lambda: FakeClock(TODAY))
    monkeypatch.setattr(
        cli, "GitHubGraphqlAdapter", lambda token: GitHubGraphqlAdapter(token, client=client_for(_github))
    )
    monkeypatch.setattr(
        cli,
        "GitHubPublicCommitsAdapter",
        lambda token: GitHubPublicCommitsAdapter(token, client=client_for(_github)),
    )
    monkeypatch.setattr(
        cli,
        "SitemapPostsAdapter",
        lambda published: SitemapPostsAdapter(published=published, client=client_for(site_handler())),
    )
    monkeypatch.chdir(Path(__file__).parent)  # no stray .env


@pytest.fixture
def readme(tmp_path: Path) -> Path:
    path = tmp_path / "README.md"
    path.write_text('<img src="assets/header.svg" alt="h">\n<!-- recent:start -->\n<!-- recent:end -->\n')
    return path


def _generate(tmp_path: Path, readme: Path) -> int:
    return cli.main(["generate", "--config", str(CONFIG), "--out", str(tmp_path), "--readme", str(readme)])


def test_generate_writes_the_panels_link_tiles_and_recent_tiles(
    wired: None, tmp_path: Path, readme: Path
) -> None:
    code = _generate(tmp_path, readme)

    assert code == 0
    assert sorted(p.name for p in tmp_path.glob("*.svg")) == [
        "career.svg",
        "chain.svg",
        "header.svg",
        "link-linkedin.svg",
        "link-mail.svg",
        "link-site.svg",
        "next.svg",
        "recent-1.svg",
        "recent-2.svg",
        "recent-3.svg",
        "recent-head.svg",
        "stack.svg",
    ]
    block = readme.read_text()
    assert 'href="https://benwolfaardt.com/blog/avalanche-c-chain-fees?utm_source=github-readme"' in block
    assert block.count("assets/recent-") == 4


def test_an_unreadable_site_keeps_the_previous_recent_tiles(
    wired: None,
    tmp_path: Path,
    readme: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _generate(tmp_path, readme)
    before = readme.read_text()
    monkeypatch.setattr(
        cli,
        "SitemapPostsAdapter",
        lambda published: SitemapPostsAdapter(
            published=published, client=client_for(lambda _: httpx.Response(503))
        ),
    )

    code = _generate(tmp_path, readme)

    assert code == 0
    assert "keeping the previous recent-content tiles" in caplog.text
    assert readme.read_text() == before
    assert (tmp_path / "recent-1.svg").exists()


def test_a_readme_without_the_markers_fails(wired: None, tmp_path: Path) -> None:
    bare = tmp_path / "README.md"
    bare.write_text("no markers")

    assert _generate(tmp_path, bare) == 1


def test_a_second_generate_changes_nothing(
    wired: None, tmp_path: Path, readme: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    _generate(tmp_path, readme)
    caplog.clear()

    _generate(tmp_path, readme)

    assert "0 changed: none" in caplog.text


def test_generate_without_a_token_fails_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv("PROFILE_TOKEN", raising=False)
    monkeypatch.chdir(Path(__file__).parent)

    code = cli.main(["generate", "--config", str(CONFIG), "--out", str(tmp_path / "assets")])

    assert code == 1
    assert "profile_token" in caplog.text
    assert not (tmp_path / "assets").exists()


def test_an_expired_token_fails_loudly_and_keeps_the_old_assets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("PROFILE_TOKEN", "expired")
    monkeypatch.setattr(cli, "SystemClock", lambda: FakeClock(TODAY))
    monkeypatch.setattr(
        cli,
        "GitHubGraphqlAdapter",
        lambda token: GitHubGraphqlAdapter(token, client=client_for(lambda _: httpx.Response(401))),
    )
    monkeypatch.setattr(
        cli,
        "GitHubPublicCommitsAdapter",
        lambda token: GitHubPublicCommitsAdapter(token, client=client_for(_github)),
    )
    monkeypatch.chdir(Path(__file__).parent)
    (tmp_path / "chain.svg").write_text("previous")

    code = cli.main(["generate", "--config", str(CONFIG), "--out", str(tmp_path)])

    assert code == 1
    assert "HTTP 401" in caplog.text
    assert (tmp_path / "chain.svg").read_text() == "previous"


def test_a_bad_config_fails_before_any_network_call(
    wired: None, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    bad = tmp_path / "profile.yaml"
    bad.write_text("login: x\n")

    code = cli.main(["generate", "--config", str(bad), "--out", str(tmp_path / "out")])

    assert code == 1
    assert "invalid config" in caplog.text


def _assets(tmp_path: Path, svg: str = '<svg xmlns="http://www.w3.org/2000/svg"/>') -> Path:
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "header.svg").write_text(svg)
    return assets


def test_check_passes_on_clean_assets_and_readme(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assets = _assets(tmp_path)
    readme = tmp_path / "README.md"
    readme.write_text('<img src="assets/header.svg" alt="header">')

    code = cli.main(["check", "--assets", str(assets), "--readme", str(readme)])

    assert code == 0
    assert "1 SVGs and the README are clean" in capsys.readouterr().out


def test_check_fails_on_a_forbidden_svg_and_a_dangling_image(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assets = _assets(tmp_path, '<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>')
    readme = tmp_path / "README.md"
    readme.write_text('<img src="assets/gone.svg" alt="x">')

    code = cli.main(["check", "--assets", str(assets), "--readme", str(readme)])

    err = capsys.readouterr().err
    assert code == 1
    assert "script element" in err
    assert "assets/gone.svg: no such asset" in err


def test_no_arguments_means_generate(
    wired: None, tmp_path: Path, readme: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "_REPO_DIR", tmp_path)
    monkeypatch.setattr(cli, "_GENERATOR_DIR", Path(CONFIG).parents[1])

    assert cli.main([]) == 0
