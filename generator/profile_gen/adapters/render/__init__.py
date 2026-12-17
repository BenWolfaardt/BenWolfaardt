"""SVG rendering: panel geometry, CSS keyframes, Jinja templates and the asset writer."""

from profile_gen.adapters.render.readme import recent_block, splice_recent
from profile_gen.adapters.render.svg_writer import AssetWriter, SvgRenderer


__all__ = ["AssetWriter", "SvgRenderer", "recent_block", "splice_recent"]
