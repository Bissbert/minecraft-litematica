"""Tests for the light-level / mob-spawn checker (E.2)."""

from __future__ import annotations

import numpy as np
import pytest

from litematica.core.material import SingleBlockMaterial
from litematica.core.types import BlockState, Vec3Int
from litematica.scene.scene import Scene
from litematica.shapes.box import Box
from litematica.analysis import compute_light_levels, find_dark_spawn_spots, LIGHT_SOURCES
from litematica.analysis.lighting import _bounds_of, TRANSPARENT


# ---------------------------------------------------------------------------
# Module-level API smoke tests
# ---------------------------------------------------------------------------

def test_light_sources_has_torch():
    assert "minecraft:torch" in LIGHT_SOURCES
    assert LIGHT_SOURCES["minecraft:torch"] == 14


def test_light_sources_has_glowstone():
    assert LIGHT_SOURCES["minecraft:glowstone"] == 15


# ---------------------------------------------------------------------------
# Helpers for building minimal block maps
# ---------------------------------------------------------------------------

def _flat_platform(
    x0: int, x1: int, z0: int, z1: int, y: int, block_id: str = "minecraft:cobblestone"
) -> dict:
    """Solid platform of blocks at height y."""
    blocks = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            blocks[(x, y, z)] = BlockState(block_id)
    return blocks


def _add_air_layer(blocks: dict, x0: int, x1: int, z0: int, z1: int, y: int) -> None:
    """Add air blocks above the platform."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            blocks[(x, y, z)] = BlockState("minecraft:air")


# ---------------------------------------------------------------------------
# compute_light_levels tests
# ---------------------------------------------------------------------------

def test_light_propagation_from_torch():
    """A torch should illuminate its immediate neighbours."""
    blocks: dict = {}
    # 5x5 cobble floor at y=0
    for x in range(5):
        for z in range(5):
            blocks[(x, 0, z)] = BlockState("minecraft:cobblestone")
    # Air layer at y=1
    for x in range(5):
        for z in range(5):
            blocks[(x, 1, z)] = BlockState("minecraft:air")
    # Torch at centre (2, 1, 2)
    blocks[(2, 1, 2)] = BlockState("minecraft:torch")

    bounds = _bounds_of(blocks)
    grid = compute_light_levels(blocks, bounds)

    (min_x, min_y, min_z), _ = bounds
    # Torch cell itself should be at emission level (14)
    gx, gy, gz = 2 - min_x, 1 - min_y, 2 - min_z
    assert grid[gx, gy, gz] == 14

    # Immediate neighbour (distance 1) should be ≥ 13
    assert grid[gx + 1, gy, gz] >= 13


def test_light_does_not_pass_through_opaque_wall():
    """Opaque blocks should stop light propagation."""
    blocks: dict = {}
    # Floor
    for x in range(7):
        blocks[(x, 0, 0)] = BlockState("minecraft:cobblestone")
    # Air strip at y=1
    for x in range(7):
        blocks[(x, 1, 0)] = BlockState("minecraft:air")
    # Torch at x=0
    blocks[(0, 1, 0)] = BlockState("minecraft:torch")
    # Solid wall at x=3 (opaque)
    blocks[(3, 1, 0)] = BlockState("minecraft:cobblestone")

    bounds = _bounds_of(blocks)
    grid = compute_light_levels(blocks, bounds)
    (min_x, min_y, min_z), _ = bounds

    # x=6 is beyond the wall; light should not reach level ≥ 10 there
    gx = 6 - min_x
    gy = 1 - min_y
    gz = 0 - min_z
    assert grid[gx, gy, gz] < 10, "Light should not penetrate opaque wall"


def test_grid_shape_matches_bounds():
    blocks = _flat_platform(0, 3, 0, 3, 0)
    bounds = _bounds_of(blocks)
    (min_x, min_y, min_z), (max_x, max_y, max_z) = bounds
    grid = compute_light_levels(blocks, bounds)
    assert grid.shape == (max_x - min_x + 1, max_y - min_y + 1, max_z - min_z + 1)


# ---------------------------------------------------------------------------
# find_dark_spawn_spots tests
# ---------------------------------------------------------------------------

def _build_hollow_cobble_box_with_torch() -> dict:
    """
    Build a 10×3×10 hollow cobblestone enclosure (floor only, 1-block walls)
    with a torch at the centre of the floor.

    Interior air is at y=1.  Corners of the interior are far from the torch.
    """
    blocks: dict = {}

    # Solid floor at y=0 (10×10)
    for x in range(10):
        for z in range(10):
            blocks[(x, 0, z)] = BlockState("minecraft:cobblestone")

    # North / south walls (z=0 and z=9) — 1 block thick, 1 block tall
    for x in range(10):
        blocks[(x, 1, 0)] = BlockState("minecraft:cobblestone")
        blocks[(x, 1, 9)] = BlockState("minecraft:cobblestone")

    # East / west walls (x=0 and x=9)
    for z in range(1, 9):
        blocks[(0, 1, z)] = BlockState("minecraft:cobblestone")
        blocks[(9, 1, z)] = BlockState("minecraft:cobblestone")

    # Interior air at y=1
    for x in range(1, 9):
        for z in range(1, 9):
            blocks[(x, 1, z)] = BlockState("minecraft:air")

    # Torch at centre (4, 1, 4) — replaces an air block
    blocks[(4, 1, 4)] = BlockState("minecraft:torch")

    return blocks


def test_find_dark_spawn_spots_corners_flagged():
    """Corners of the hollow box should be flagged as dark spawn locations."""
    blocks = _build_hollow_cobble_box_with_torch()
    dark = find_dark_spawn_spots(blocks, threshold=7)

    assert len(dark) >= 1, (
        "At least one corner should be dark (light level < 7) "
        f"but got {len(dark)} dark spots"
    )
    # All returned positions should be air blocks
    for pos in dark:
        block = blocks.get(pos)
        assert block is not None and block.id in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"), (
            f"Dark spot {pos} is not an air block: {block}"
        )


def test_find_dark_spots_sorted_by_y_x_z():
    """Output should be sorted by (y, x, z)."""
    blocks = _build_hollow_cobble_box_with_torch()
    dark = find_dark_spawn_spots(blocks, threshold=15)  # high threshold → more spots

    for i in range(len(dark) - 1):
        assert dark[i] <= dark[i + 1] or (dark[i][1], dark[i][0], dark[i][2]) <= (
            dark[i + 1][1], dark[i + 1][0], dark[i + 1][2]
        ), f"Output not sorted at index {i}: {dark[i]} vs {dark[i+1]}"


def test_find_dark_spots_no_floor_flagged():
    """Solid cobblestone floor blocks must never appear in dark spawn spots."""
    blocks = _build_hollow_cobble_box_with_torch()
    dark = find_dark_spawn_spots(blocks, threshold=7)

    for pos in dark:
        assert pos[1] != 0, f"Floor block at y=0 was incorrectly flagged: {pos}"


def test_find_dark_spots_high_threshold_includes_lit_areas():
    """With threshold=15, nearly every interior air cell should be flagged."""
    blocks = _build_hollow_cobble_box_with_torch()
    # threshold=15 means every cell with level < 15 is flagged (most of them)
    dark = find_dark_spawn_spots(blocks, threshold=15)
    interior_air_count = sum(
        1 for (x, y, z), b in blocks.items()
        if b.id == "minecraft:air"
    )
    assert len(dark) <= interior_air_count, "Should not flag more than interior air cells"
    assert len(dark) >= 1, "At least one spot must be dark with threshold=15"


def test_find_dark_spots_empty_blocks():
    """Empty block map should return empty list without error."""
    dark = find_dark_spawn_spots({}, threshold=7)
    assert dark == []


def test_find_dark_spots_no_torch_all_dark():
    """Without any light source, all interior air cells should be dark."""
    blocks = {}
    # 5×5 floor at y=0
    for x in range(5):
        for z in range(5):
            blocks[(x, 0, z)] = BlockState("minecraft:cobblestone")
    # Single air block above the centre
    blocks[(2, 1, 2)] = BlockState("minecraft:air")

    dark = find_dark_spawn_spots(blocks, threshold=7)
    # The single air block above solid floor with no light should be flagged
    assert (2, 1, 2) in dark


def test_scene_accepted_as_input():
    """find_dark_spawn_spots should accept a Scene object directly."""
    scene = Scene(name="test_lighting")
    scene.add(
        shape=Box(width=5.0, height=1.0, depth=5.0),
        material=SingleBlockMaterial("minecraft:cobblestone"),
    )
    # Should not raise
    dark = find_dark_spawn_spots(scene, threshold=7)
    assert isinstance(dark, list)
