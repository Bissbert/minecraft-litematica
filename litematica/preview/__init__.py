"""Headless preview rendering for Litematica scenes.

Re-exports:
    - :func:`render_top_down` — top-down PNG (highest block per column)
    - :func:`render_isometric` — simple painter's-algorithm iso PNG
    - :data:`BLOCK_PALETTE` — ``block_id → (R, G, B)`` mapping
    - :func:`color_for_block` — look up a colour with fallback to magenta
"""

from .render import render_top_down, render_isometric
from .palette import BLOCK_PALETTE, color_for_block

__all__ = [
    "render_top_down",
    "render_isometric",
    "BLOCK_PALETTE",
    "color_for_block",
]
