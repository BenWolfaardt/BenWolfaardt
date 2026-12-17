"""Command-line entry point and composition root: builds the adapters, wires them into the service, and
maps the outcome to an exit code."""

from __future__ import annotations

import argparse
import logging
import sys

from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

from profile_gen.adapters.clock import SystemClock
from profile_gen.adapters.config import load_content, load_settings
from profile_gen.adapters.github import GitHubGraphqlAdapter, GitHubPublicCommitsAdapter
from profile_gen.adapters.render import AssetWriter, SvgRenderer, recent_block, splice_recent
from profile_gen.adapters.site import SitemapPostsAdapter
from profile_gen.core.exceptions import ProfileError
from profile_gen.core.interactors.check_assets import find_readme_problems, find_svg_problems
from profile_gen.core.models.site_post import SitePost
from profile_gen.services import BuildProfileRequest, BuildProfileService


_GENERATOR_DIR = Path(__file__).resolve().parents[2]
_REPO_DIR = _GENERATOR_DIR.parent
_EXIT_OK, _EXIT_FAILED = 0, 1

logger = logging.getLogger("profile_gen")


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(_with_default_command(argv))
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        code: int = args.run(args)
    except ProfileError as exc:
        logger.error("%s", exc)  # noqa: TRY400 - the message is the whole story, a traceback adds nothing
        return _EXIT_FAILED
    except Exception as exc:
        logger.exception("unexpected %s: %s", type(exc).__name__, exc)  # noqa: TRY401
        return _EXIT_FAILED
    else:
        return code


def _with_default_command(argv: Sequence[str] | None) -> list[str]:
    """`python -m profile_gen` with no arguments generates, which is what the scheduled workflow wants."""
    args = list(sys.argv[1:] if argv is None else argv)
    return args or ["generate"]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="profile_gen")
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate", help="read GitHub and write the SVG panels")
    generate.add_argument("--config", type=Path, default=_GENERATOR_DIR / "configs" / "profile.yaml")
    generate.add_argument("--out", type=Path, default=_REPO_DIR / "assets")
    generate.add_argument("--readme", type=Path, default=_REPO_DIR / "README.md")
    generate.set_defaults(run=_generate)

    check = sub.add_parser("check", help="validate the committed SVGs and the README that embeds them")
    check.add_argument("--assets", type=Path, default=_REPO_DIR / "assets")
    check.add_argument("--readme", type=Path, default=_REPO_DIR / "README.md")
    check.set_defaults(run=_check)
    return parser


def _generate(args: argparse.Namespace) -> int:
    settings = load_settings()
    content = load_content(args.config)
    token = settings.profile_token.get_secret_value()
    with (
        closing(GitHubGraphqlAdapter(token)) as graphql,
        closing(GitHubPublicCommitsAdapter(token)) as commits,
        closing(SitemapPostsAdapter(published=content.site_published)) as site,
    ):
        service = BuildProfileService(
            contributions=graphql, commits=commits, stats=graphql, site=site, clock=SystemClock()
        )
        result = service.run(BuildProfileRequest(login=content.login, since=content.since))
    svgs = SvgRenderer().render_all(result.view, content, result.posts)
    if result.posts:
        _write_recent_block(args.readme, result.posts)
    changed = AssetWriter(args.out).write(svgs)
    logger.info("wrote %d panels, %d changed: %s", len(svgs), len(changed), ", ".join(changed) or "none")
    return _EXIT_OK


def _write_recent_block(readme: Path, posts: tuple[SitePost, ...]) -> None:
    text = readme.read_text(encoding="utf-8")
    updated = splice_recent(text, recent_block(posts))
    if updated != text:
        readme.write_text(updated, encoding="utf-8")


def _check(args: argparse.Namespace) -> int:
    svgs = sorted(args.assets.glob("*.svg"))
    problems = [p for svg in svgs for p in find_svg_problems(svg.name, svg.read_text(encoding="utf-8"))]
    problems += find_readme_problems(
        args.readme.read_text(encoding="utf-8"), {f"assets/{svg.name}" for svg in svgs}
    )
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return _EXIT_FAILED
    print(f"{len(svgs)} SVGs and the README are clean")
    return _EXIT_OK
