from __future__ import annotations

from pathlib import Path

from profile_gen.adapters.render.svg_writer import AssetWriter, SvgRenderer
from profile_gen.controllers import cli
from profile_gen.core.models.profile_content import ProfileContent
from tests.factories import make_view


def test_service_renderer_writer_and_check_agree(tmp_path: Path, content: ProfileContent) -> None:
    assets = tmp_path / "assets"
    AssetWriter(assets).write(SvgRenderer().render_all(make_view(), content))
    readme = tmp_path / "README.md"
    readme.write_text(
        "\n".join(
            f'<img src="assets/{p}.svg" alt="{p}">' for p in ("header", "chain", "stack", "career", "next")
        )
    )

    assert cli.main(["check", "--assets", str(assets), "--readme", str(readme)]) == 0
