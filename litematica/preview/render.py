"""Headless preview renderer for Litematica scenes.

Produces top-down and simple isometric PNG images from a voxelized scene.
Requires Pillow — install with::

    pip install 'litematica-framework[preview]'

All PIL imports are lazy so the module can be imported even without Pillow
(the functions themselves will raise an informative ImportError).
"""

from __future__ import annotations

from typing import Dict, Tuple, Union

from ..core.types import BlockState, Vec3Int
from .palette import color_for_block

# Type alias for the block map accepted by the render functions.
BlockMap = Dict[Vec3Int, BlockState]

_PILLOW_ERROR = (
    "Preview rendering requires Pillow. "
    "Install with: pip install 'litematica-framework[preview]'"
)


def _coerce_to_blocks(scene_or_blocks) -> BlockMap:
    """Accept either a Scene or a pre-voxelised BlockMap."""
    if isinstance(scene_or_blocks, dict):
        return scene_or_blocks
    # Assume it's a Scene object
    return scene_or_blocks.voxelize()


def _compute_bounds(
    blocks: BlockMap,
) -> Tuple[int, int, int, int, int, int]:
    """Return (min_x, min_y, min_z, max_x, max_y, max_z)."""
    xs = [p[0] for p in blocks]
    ys = [p[1] for p in blocks]
    zs = [p[2] for p in blocks]
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def _is_air(block: BlockState) -> bool:
    return block.id in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air")


def render_top_down(
    scene_or_blocks: Union["Scene", BlockMap],  # noqa: F821
    output_path: str,
    scale: int = 4,
) -> None:
    """Render a top-down PNG.

    For each (x, z) column, the highest non-air block determines the pixel
    colour.  Each block is drawn as a ``scale × scale`` square.

    Args:
        scene_or_blocks: A :class:`~litematica.scene.scene.Scene` (its
            :meth:`~litematica.scene.scene.Scene.voxelize` method is called
            automatically) *or* a pre-computed ``Dict[Vec3Int, BlockState]``.
        output_path: Destination file path (e.g. ``"/tmp/preview.png"``).
        scale: Pixel size of each block cell (default 4).

    Raises:
        ImportError: If Pillow is not installed.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise ImportError(_PILLOW_ERROR)

    blocks = _coerce_to_blocks(scene_or_blocks)
    if not blocks:
        img = Image.new("RGB", (scale, scale), (0, 0, 0))
        img.save(output_path)
        return

    min_x, min_y, min_z, max_x, max_y, max_z = _compute_bounds(blocks)
    width = max_x - min_x + 1
    depth = max_z - min_z + 1

    # Build (x, z) → highest-y non-air block
    top: Dict[Tuple[int, int], Tuple[int, BlockState]] = {}
    for (x, y, z), block in blocks.items():
        if _is_air(block):
            continue
        key = (x, z)
        if key not in top or y > top[key][0]:
            top[key] = (y, block)

    img = Image.new("RGB", (width * scale, depth * scale), (135, 206, 235))
    draw = ImageDraw.Draw(img)

    for (x, z), (_, block) in top.items():
        colour = color_for_block(block.id)
        px = (x - min_x) * scale
        pz = (z - min_z) * scale
        draw.rectangle([px, pz, px + scale - 1, pz + scale - 1], fill=colour)

    img.save(output_path)


def render_isometric(
    scene_or_blocks: Union["Scene", BlockMap],  # noqa: F821
    output_path: str,
    scale: int = 4,
) -> None:
    """Render a simple isometric PNG using a painter's algorithm.

    Blocks are sorted by ``(x + z - y)`` ascending and painted back-to-front
    as ``scale × scale`` parallelograms (diamond tops).

    Args:
        scene_or_blocks: A :class:`~litematica.scene.scene.Scene` or a
            pre-computed ``Dict[Vec3Int, BlockState]``.
        output_path: Destination file path.
        scale: Pixel size of each block step (default 4).

    Raises:
        ImportError: If Pillow is not installed.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise ImportError(_PILLOW_ERROR)

    blocks = _coerce_to_blocks(scene_or_blocks)
    if not blocks:
        img = Image.new("RGB", (scale, scale), (0, 0, 0))
        img.save(output_path)
        return

    # Filter out air
    solid = {pos: blk for pos, blk in blocks.items() if not _is_air(blk)}
    if not solid:
        img = Image.new("RGB", (scale, scale), (135, 206, 235))
        img.save(output_path)
        return

    min_x, min_y, min_z, max_x, max_y, max_z = _compute_bounds(solid)

    width_px = (max_x - min_x + max_z - min_z + 2) * scale
    height_px = (max_x - min_x + max_z - min_z + max_y - min_y + 3) * scale

    offset_x = (max_z - min_z + 1) * scale  # shift right so left side visible
    offset_y = height_px // 2               # start in the vertical middle-ish

    img = Image.new("RGB", (max(width_px, 1), max(height_px, 1)), (135, 206, 235))
    draw = ImageDraw.Draw(img)

    # Sort by painter's depth (back-to-front)
    sorted_blocks = sorted(solid.items(), key=lambda kv: kv[0][0] + kv[0][2] - kv[0][1])

    for (x, y, z), block in sorted_blocks:
        # Iso projection
        sx = (x - min_x) - (z - min_z)
        sy = (x - min_x + z - min_z) // 2 - (y - min_y)

        px = offset_x + sx * scale
        py = offset_y + sy * scale

        colour = color_for_block(block.id)
        # Darken for left/right faces for a simple 3-D feel
        dark = tuple(max(0, c - 40) for c in colour)
        darker = tuple(max(0, c - 70) for c in colour)

        # Top face — diamond
        top_poly = [
            (px, py - scale // 2),
            (px + scale, py),
            (px, py + scale // 2),
            (px - scale, py),
        ]
        # Right face
        right_poly = [
            (px, py + scale // 2),
            (px + scale, py),
            (px + scale, py + scale),
            (px, py + scale + scale // 2),
        ]
        # Left face
        left_poly = [
            (px - scale, py),
            (px, py + scale // 2),
            (px, py + scale + scale // 2),
            (px - scale, py + scale),
        ]

        draw.polygon(right_poly, fill=dark)
        draw.polygon(left_poly, fill=darker)
        draw.polygon(top_poly, fill=colour)

    img.save(output_path)
