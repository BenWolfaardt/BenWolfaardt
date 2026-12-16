"""Pure functions with no I/O."""

from profile_gen.core.interactors.block_hash import GENESIS_PREV_HASH, hash_block
from profile_gen.core.interactors.build_chain import build_chain
from profile_gen.core.interactors.build_year_strip import build_year_strip
from profile_gen.core.interactors.check_assets import MAX_SVG_BYTES, find_readme_problems, find_svg_problems
from profile_gen.core.interactors.streaks import compute_streaks


__all__ = [
    "GENESIS_PREV_HASH",
    "MAX_SVG_BYTES",
    "build_chain",
    "build_year_strip",
    "compute_streaks",
    "find_readme_problems",
    "find_svg_problems",
    "hash_block",
]
