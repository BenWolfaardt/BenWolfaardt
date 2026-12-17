"""Renders the panels to SVG text and writes them where the README expects them."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError

from profile_gen.adapters.render import panels
from profile_gen.adapters.render.panels import Panel
from profile_gen.core.exceptions import RenderError
from profile_gen.core.interactors.check_assets import find_svg_problems
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent
from profile_gen.core.models.site_post import SitePost
from profile_gen.core.models.theme import Theme


_TEMPLATES = Path(__file__).parent / "templates"


class SvgRenderer:
    """Same input, same bytes: nothing here reads the clock or a random source."""

    def __init__(self, theme: Theme | None = None) -> None:
        self._theme = theme or Theme()
        self._env = Environment(
            loader=FileSystemLoader(_TEMPLATES),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def render_all(
        self, view: ChainView, content: ProfileContent, posts: tuple[SitePost, ...] = ()
    ) -> dict[str, str]:
        """File name to SVG text. Raises `RenderError` if a panel fails its own budget or content rules.

        With no `posts` the recent-content tiles are left out, so the writer keeps the previous ones.
        """
        theme = self._theme
        built = [
            panels.header_panel(content, theme),
            panels.chain_panel(view, theme),
            panels.stack_panel(view, content, theme),
            panels.career_panel(content, theme),
            *panels.next_panels(content, theme),
            *panels.recent_panels(posts, theme),
        ]
        return {f"{p.name}.svg": self._render(p) for p in built}

    def _render(self, panel: Panel) -> str:
        try:
            svg = self._env.get_template(panel.template).render(
                height=panel.height,
                width=panel.width,
                inset=panel.inset,
                gap_top=panel.gap_top,
                title=panel.title,
                desc=panel.desc,
                **panel.context,
            )
        except TemplateError as exc:
            raise RenderError(panel.name, str(exc)) from exc
        problems = find_svg_problems(f"{panel.name}.svg", svg)
        if problems:
            raise RenderError(panel.name, "; ".join(problems))
        return svg


class AssetWriter:
    """Writes SVGs into one directory and reports which files actually changed."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def write(self, svgs: dict[str, str]) -> list[str]:
        self._directory.mkdir(parents=True, exist_ok=True)
        changed = []
        for name, svg in sorted(svgs.items()):
            target = self._directory / name
            if target.exists() and target.read_text(encoding="utf-8") == svg:
                continue
            target.write_text(svg, encoding="utf-8")
            changed.append(name)
        return changed
