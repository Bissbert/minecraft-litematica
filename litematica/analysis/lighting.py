"""Light-level propagation and mob-spawn analysis.

Implements a simplified version of Minecraft's BFS light propagation to
identify positions that would allow mob spawning (light level < threshold).

Usage::

    from litematica.analysis.lighting import find_dark_spawn_spots

    dark_spots = find_dark_spawn_spots(scene)
    for x, y, z in dark_spots:
        print(f"Potential mob spawn at ({x}, {y}, {z})")
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Tuple, Union

import numpy as np

from ..core.types import BlockState, Vec3Int

# ---------------------------------------------------------------------------
# Block classification tables
# ---------------------------------------------------------------------------

LIGHT_SOURCES: dict[str, int] = {
    "minecraft:torch": 14,
    "minecraft:wall_torch": 14,
    "minecraft:glowstone": 15,
    "minecraft:sea_lantern": 15,
    "minecraft:lava": 15,
    "minecraft:lantern": 15,
    "minecraft:soul_torch": 10,
    "minecraft:soul_wall_torch": 10,
    "minecraft:redstone_torch": 7,
    "minecraft:jack_o_lantern": 15,
    "minecraft:shroomlight": 15,
    "minecraft:beacon": 15,
    "minecraft:magma_block": 3,
    "minecraft:soul_lantern": 10,
    "minecraft:campfire": 15,
    "minecraft:soul_campfire": 10,
    "minecraft:conduit": 15,
    "minecraft:end_rod": 14,
    "minecraft:end_portal_frame": 1,
    "minecraft:amethyst_cluster": 5,
}

TRANSPARENT: set[str] = {
    "minecraft:air",
    "minecraft:cave_air",
    "minecraft:void_air",
    "minecraft:glass",
    "minecraft:glass_pane",
    "minecraft:water",
    "minecraft:oak_leaves",
    "minecraft:spruce_leaves",
    "minecraft:birch_leaves",
    "minecraft:jungle_leaves",
    "minecraft:acacia_leaves",
    "minecraft:dark_oak_leaves",
    "minecraft:azalea_leaves",
    "minecraft:flowering_azalea_leaves",
    "minecraft:cherry_leaves",
    "minecraft:torch",
    "minecraft:wall_torch",
    "minecraft:soul_torch",
    "minecraft:soul_wall_torch",
    "minecraft:redstone_torch",
    "minecraft:lantern",
    "minecraft:soul_lantern",
    "minecraft:rail",
    "minecraft:powered_rail",
    "minecraft:detector_rail",
    "minecraft:activator_rail",
    "minecraft:redstone_wire",
    "minecraft:carpet",
    "minecraft:white_carpet",
    "minecraft:orange_carpet",
    "minecraft:magenta_carpet",
    "minecraft:light_blue_carpet",
    "minecraft:yellow_carpet",
    "minecraft:lime_carpet",
    "minecraft:pink_carpet",
    "minecraft:gray_carpet",
    "minecraft:light_gray_carpet",
    "minecraft:cyan_carpet",
    "minecraft:purple_carpet",
    "minecraft:blue_carpet",
    "minecraft:brown_carpet",
    "minecraft:green_carpet",
    "minecraft:red_carpet",
    "minecraft:black_carpet",
    # Tinted glass blocks light
    # but regular glass / glass pane lets light pass
}

# Blocks that reduce light by 2 (instead of 1) per traversal step
LIGHT_ATTENUATORS: set[str] = {
    "minecraft:water",
    "minecraft:ice",
}

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

BlockMap = Dict[Vec3Int, BlockState]


def _get_blocks(scene_or_blocks) -> BlockMap:
    """Accept a Scene object or a pre-voxelised block map."""
    if isinstance(scene_or_blocks, dict):
        return scene_or_blocks
    return scene_or_blocks.voxelize()


def _bounds_of(blocks: BlockMap) -> Tuple[Vec3Int, Vec3Int]:
    """Return ((min_x, min_y, min_z), (max_x, max_y, max_z))."""
    xs = [p[0] for p in blocks]
    ys = [p[1] for p in blocks]
    zs = [p[2] for p in blocks]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_light_levels(
    blocks: BlockMap,
    bounds: Tuple[Vec3Int, Vec3Int],
) -> np.ndarray:
    """BFS-based light propagation matching Minecraft's block-light rules.

    The returned grid has shape ``(nx, ny, nz)`` where the first axis maps to
    the X range ``[min_x, max_x]`` (inclusive), and so on.  Index a position
    ``(x, y, z)`` as ``grid[x - min_x, y - min_y, z - min_z]``.

    Args:
        blocks: Voxelised block map ``(x, y, z) → BlockState``.
        bounds: ``((min_x, min_y, min_z), (max_x, max_y, max_z))`` — the
            tight AABB of the block map.  Positions outside the AABB are
            treated as air with light level 0.

    Returns:
        3-D ``int8`` numpy array of light levels (0–15).
    """
    (min_x, min_y, min_z), (max_x, max_y, max_z) = bounds

    nx = max_x - min_x + 1
    ny = max_y - min_y + 1
    nz = max_z - min_z + 1

    grid = np.zeros((nx, ny, nz), dtype=np.int8)

    queue: deque[Tuple[int, int, int, int]] = deque()  # (gx, gy, gz, level)

    # Initialise light sources
    for (x, y, z), block in blocks.items():
        emission = LIGHT_SOURCES.get(block.id, 0)
        if emission > 0:
            gx, gy, gz = x - min_x, y - min_y, z - min_z
            if 0 <= gx < nx and 0 <= gy < ny and 0 <= gz < nz:
                if emission > grid[gx, gy, gz]:
                    grid[gx, gy, gz] = emission
                    queue.append((gx, gy, gz, emission))

    neighbours = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

    while queue:
        gx, gy, gz, level = queue.popleft()

        if level <= 1:
            continue

        for dx, dy, dz in neighbours:
            nx2, ny2, nz2 = gx + dx, gy + dy, gz + dz

            if not (0 <= nx2 < nx and 0 <= ny2 < ny and 0 <= nz2 < nz):
                continue

            world_pos = (nx2 + min_x, ny2 + min_y, nz2 + min_z)
            block = blocks.get(world_pos)
            block_id = block.id if block is not None else "minecraft:air"

            # Opaque non-source blocks stop propagation
            if block_id not in TRANSPARENT and block_id not in LIGHT_SOURCES:
                continue

            # Attenuating blocks cost 2 instead of 1
            cost = 2 if block_id in LIGHT_ATTENUATORS else 1
            new_level = max(0, level - cost)

            if new_level > grid[nx2, ny2, nz2]:
                grid[nx2, ny2, nz2] = new_level
                if new_level > 1:
                    queue.append((nx2, ny2, nz2, new_level))

    return grid


def find_dark_spawn_spots(
    scene_or_blocks: Union["Scene", BlockMap],  # noqa: F821
    threshold: int = 7,
) -> List[Vec3Int]:
    """Find air positions above opaque blocks where light level < threshold.

    These represent locations where hostile mobs can spawn in vanilla
    Minecraft (light level ≤ 7).

    Args:
        scene_or_blocks: A :class:`~litematica.scene.scene.Scene` or a
            pre-voxelised ``Dict[Vec3Int, BlockState]``.
        threshold: Flag positions with light level strictly less than this
            value (default 7, matching vanilla mob-spawn rules).

    Returns:
        Sorted list of ``(x, y, z)`` tuples, ordered by ``(y, x, z)``.
    """
    blocks = _get_blocks(scene_or_blocks)
    if not blocks:
        return []

    bounds = _bounds_of(blocks)
    (min_x, min_y, min_z), (max_x, max_y, max_z) = bounds

    grid = compute_light_levels(blocks, bounds)

    dark_spots: List[Vec3Int] = []

    for (x, y, z), block in blocks.items():
        # Must be an air block
        if block.id not in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
            continue

        # The block directly below must be opaque (non-transparent)
        below_pos = (x, y - 1, z)
        below = blocks.get(below_pos)
        if below is None:
            continue
        if below.id in TRANSPARENT:
            continue

        # Check light level at this air cell
        gx, gy, gz = x - min_x, y - min_y, z - min_z
        nx_size, ny_size, nz_size = grid.shape
        if not (0 <= gx < nx_size and 0 <= gy < ny_size and 0 <= gz < nz_size):
            continue

        light = int(grid[gx, gy, gz])
        if light < threshold:
            dark_spots.append((x, y, z))

    return sorted(dark_spots, key=lambda p: (p[1], p[0], p[2]))
