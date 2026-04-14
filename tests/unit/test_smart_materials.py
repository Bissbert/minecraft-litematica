"""
Unit tests for Workstream B — Smart Materials.

Covers:
  B.1  LayeredMaterial
  B.2  SlopeAwareMaterial
  B.3  SeamComponent
"""

from __future__ import annotations

import random
from typing import Dict

import pytest

from litematica.core.component import BuildContext, ShapeComponent
from litematica.core.material import SingleBlockMaterial
from litematica.core.transform import Transform
from litematica.core.types import BlockState, Vec3Int
from litematica.materials.smart import LayeredMaterial, SeamComponent, SlopeAwareMaterial
from litematica.shapes.box import Box
from litematica.shapes.sphere import Sphere


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _single(block_id: str) -> SingleBlockMaterial:
    return SingleBlockMaterial(block_id=block_id)


# ---------------------------------------------------------------------------
# B.1  LayeredMaterial
# ---------------------------------------------------------------------------


class TestLayeredMaterial:
    """LayeredMaterial routes to top/side/bottom via normal[1]."""

    def _material(self) -> LayeredMaterial:
        return LayeredMaterial(
            top=_single("minecraft:grass_block"),
            side=_single("minecraft:dirt"),
            bottom=_single("minecraft:stone"),
        )

    # --- Normal-driven routing ---

    def test_upward_normal_returns_top(self):
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
        assert block.id == "minecraft:grass_block"

    def test_downward_normal_returns_bottom(self):
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
        assert block.id == "minecraft:stone"

    def test_horizontal_normal_returns_side(self):
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(1.0, 0.0, 0.0))
        assert block.id == "minecraft:dirt"

    def test_none_normal_returns_side(self):
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=None)
        assert block.id == "minecraft:dirt"

    def test_diagonal_below_threshold_returns_side(self):
        """Normal with |ny| = 0.5 (< threshold 0.7) should yield side."""
        mat = self._material()
        # |ny| = 0.5 < 0.7 threshold
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.866, 0.5, 0.0))
        assert block.id == "minecraft:dirt"

    def test_diagonal_above_threshold_upward_returns_top(self):
        """Normal with |ny| = 0.8 (> threshold 0.7) pointing up → top."""
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.6, 0.8, 0.0))
        assert block.id == "minecraft:grass_block"

    def test_custom_threshold(self):
        """Setting threshold=0.5 causes |ny|=0.6 to route to top."""
        mat = LayeredMaterial(
            top=_single("minecraft:grass_block"),
            side=_single("minecraft:dirt"),
            bottom=_single("minecraft:stone"),
            threshold=0.5,
        )
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.8, 0.6, 0.0))
        assert block.id == "minecraft:grass_block"

    # --- Integration with a Sphere voxelization ---

    def test_sphere_top_voxel_is_grass(self):
        """
        Voxelize a Sphere with pass_normals=True, find the topmost voxel,
        call select_block with its stored normal and assert grass_block.

        ShapeComponent.build currently does not forward normals to
        select_block automatically (that wiring belongs to the caller or a
        future update of ShapeComponent).  This test therefore manually calls
        select_block with normals from ctx.normals — which is the correct
        usage pattern for smart materials.
        """
        sphere = Sphere(radius=8.0)
        mat = self._material()
        component = ShapeComponent(
            shape=sphere,
            material=_single("minecraft:dirt"),  # placeholder for the build step
            transform=Transform.identity(),
            shell_thickness=1.0,
            pass_normals=True,
        )
        ctx = BuildContext(rng=random.Random(42))
        component.build(ctx)

        assert ctx.normals, "pass_normals=True must populate ctx.normals"

        # Find the topmost voxel (highest Y among all placed blocks).
        top_pos: Vec3Int = max(ctx.blocks.keys(), key=lambda p: p[1])
        # Find the bottommost voxel.
        bot_pos: Vec3Int = min(ctx.blocks.keys(), key=lambda p: p[1])

        top_normal = ctx.normals.get(top_pos)
        bot_normal = ctx.normals.get(bot_pos)

        assert top_normal is not None, "Topmost voxel must have a stored normal"
        assert bot_normal is not None, "Bottommost voxel must have a stored normal"

        top_block = mat.select_block(
            (float(top_pos[0]), float(top_pos[1]), float(top_pos[2])),
            normal=top_normal,
        )
        bot_block = mat.select_block(
            (float(bot_pos[0]), float(bot_pos[1]), float(bot_pos[2])),
            normal=bot_normal,
        )

        assert top_block.id == "minecraft:grass_block", (
            f"Top voxel at {top_pos} with normal {top_normal} should be grass, "
            f"got {top_block.id}"
        )
        assert bot_block.id == "minecraft:stone", (
            f"Bottom voxel at {bot_pos} with normal {bot_normal} should be stone, "
            f"got {bot_block.id}"
        )

    def test_sphere_equator_voxel_is_dirt(self):
        """An equatorial voxel (near y=0 on a centred sphere) should be dirt."""
        sphere = Sphere(radius=8.0)
        component = ShapeComponent(
            shape=sphere,
            material=_single("minecraft:air"),
            transform=Transform.identity(),
            shell_thickness=1.0,
            pass_normals=True,
        )
        ctx = BuildContext(rng=random.Random(42))
        component.build(ctx)

        mat = self._material()

        # Find the voxel with the smallest |y| — closest to the equator.
        equator_pos: Vec3Int = min(
            ctx.normals.keys(), key=lambda p: abs(p[1])
        )
        eq_normal = ctx.normals[equator_pos]
        eq_block = mat.select_block(
            (float(equator_pos[0]), float(equator_pos[1]), float(equator_pos[2])),
            normal=eq_normal,
        )
        assert eq_block.id == "minecraft:dirt", (
            f"Equator voxel at {equator_pos} with normal {eq_normal} "
            f"should be dirt, got {eq_block.id}"
        )


# ---------------------------------------------------------------------------
# B.2  SlopeAwareMaterial
# ---------------------------------------------------------------------------


class TestSlopeAwareMaterial:
    """SlopeAwareMaterial maps normal angle to full/stair/slab/side block."""

    SLAB_ID = "minecraft:cobblestone_slab"
    STAIR_ID = "minecraft:cobblestone_stairs"

    def _material(self) -> SlopeAwareMaterial:
        return SlopeAwareMaterial(
            flat_block=_single("minecraft:stone"),
            side_block=_single("minecraft:cobblestone"),
            slab_block_id=self.SLAB_ID,
            stair_block_id=self.STAIR_ID,
        )

    # --- Full flat block ---

    def test_straight_up_returns_flat(self):
        """Normal (0, 1, 0) → flat full block."""
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
        assert block.id == "minecraft:stone"

    def test_straight_down_returns_flat(self):
        """Normal (0, -1, 0) → flat full block (ceiling counts as flat)."""
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
        assert block.id == "minecraft:stone"

    # --- Stair ---

    def test_45_degree_slope_returns_stair(self):
        """Normal (0.6, 0.6, 0) normalised → stair facing east, half bottom."""
        import math

        mag = math.sqrt(0.6**2 + 0.6**2)
        nx, ny = 0.6 / mag, 0.6 / mag
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(nx, ny, 0.0))
        assert block.id == self.STAIR_ID
        props = dict(block.properties)
        assert props["facing"] == "east", f"Expected facing=east, got {props}"
        assert props["half"] == "bottom", f"Expected half=bottom, got {props}"

    def test_stair_facing_north_from_negative_z(self):
        """Dominant horizontal is -Z → facing north."""
        import math

        mag = math.sqrt(0.6**2 + 0.6**2)
        nz, ny = -0.6 / mag, 0.6 / mag
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(0.0, ny, nz))
        assert block.id == self.STAIR_ID
        assert dict(block.properties)["facing"] == "north"

    def test_stair_half_top_when_normal_points_down(self):
        """Downward-sloping surface (ny < 0) → half=top."""
        import math

        mag = math.sqrt(0.6**2 + 0.6**2)
        nx, ny = 0.6 / mag, -0.6 / mag
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(nx, ny, 0.0))
        assert block.id == self.STAIR_ID
        assert dict(block.properties)["half"] == "top"

    # --- Slab ---

    def test_gentle_slope_returns_slab(self):
        """Normal with |ny| ≈ 0.35 (0.2 < |ny| <= 0.5) → slab."""
        import math

        ny = 0.35
        nx = math.sqrt(1 - ny**2)
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(nx, ny, 0.0))
        assert block.id == self.SLAB_ID
        assert dict(block.properties)["type"] == "bottom"

    def test_gentle_slope_downward_returns_top_slab(self):
        """Downward gentle slope (ny < 0) → slab type=top."""
        import math

        ny = -0.35
        nx = math.sqrt(1 - ny**2)
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(nx, ny, 0.0))
        assert block.id == self.SLAB_ID
        assert dict(block.properties)["type"] == "top"

    # --- Side full block ---

    def test_vertical_normal_returns_side(self):
        """Normal (1, 0, 0) → side full block."""
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=(1.0, 0.0, 0.0))
        assert block.id == "minecraft:cobblestone"

    def test_none_normal_returns_side(self):
        """Missing normal → side full block."""
        mat = self._material()
        block = mat.select_block((0.0, 0.0, 0.0), normal=None)
        assert block.id == "minecraft:cobblestone"


# ---------------------------------------------------------------------------
# B.3  SeamComponent
# ---------------------------------------------------------------------------


class TestSeamComponent:
    """SeamComponent rewrites corner and edge blocks in pass 1."""

    STONE = "minecraft:stone"
    CORNER = "minecraft:chiseled_stone_bricks"
    EDGE = "minecraft:stone_bricks"

    def _build_flat_box(self, width: int = 5, depth: int = 5) -> BuildContext:
        """Place a flat 1-block-tall layer of stone at y=0."""
        ctx = BuildContext(rng=random.Random(0))
        ctx.pass_index = 0
        for x in range(width):
            for z in range(depth):
                ctx.set((x, 0, z), self.STONE)
        return ctx

    def test_seam_component_pass_0_is_noop(self):
        """In pass 0 SeamComponent must not change any blocks."""
        ctx = self._build_flat_box()
        original_blocks = dict(ctx.blocks)

        seam = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        assert 0 in seam.passes
        seam.build(ctx)  # pass_index is 0 by default

        assert ctx.blocks == original_blocks

    def test_seam_rewrites_corner_cells(self):
        """The four corner cells of a 5x5 layer should become corner_id."""
        ctx = self._build_flat_box(width=5, depth=5)

        seam = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        ctx.pass_index = 1
        seam.build(ctx)

        # True outer corners: (0,0,0), (4,0,0), (0,0,4), (4,0,4) each have
        # exactly two perpendicular solid horizontal neighbours inside the box.
        corners = [(0, 0, 0), (4, 0, 0), (0, 0, 4), (4, 0, 4)]
        for pos in corners:
            assert ctx.blocks[pos].id == self.CORNER, (
                f"Expected corner block at {pos}, got {ctx.blocks[pos].id}"
            )

    def test_seam_rewrites_edge_cells(self):
        """Cells on the perimeter with exactly one solid neighbour get edge_id."""
        ctx = self._build_flat_box(width=5, depth=5)

        seam = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        ctx.pass_index = 1
        seam.build(ctx)

        # A cell on the edge of the layer (not a corner) has only one solid
        # horizontal neighbour outside the box, so two solid neighbours inside
        # — but wait, for a 5x5 box interior cells are NOT on the seam, and
        # edge cells at y=0 face outward in one direction.
        #
        # Concretely: (2, 0, 0) has solid neighbours at (1,0,0), (3,0,0),
        # and (2,0,1) — three solid neighbours — so it is NOT a seam cell.
        # This makes sense: SeamComponent marks cells that touch *open space*.
        #
        # For a flat 5x5 solid plate, all interior cells have ≥3 solid
        # horizontal neighbours, and cells on the perimeter boundary have
        # exactly the neighbours inside the plate:
        #   - corner → 2 perpendicular neighbours → corner_id
        #   - edge face → 3 neighbours (two inside + one or more in-plane) →
        #     not rewritten.
        #
        # To get edge rewrites we need a thinner structure.  Test with a 1×5
        # strip where the end cells are edge candidates.

        # Build a 1-wide corridor along Z (x=0 only, z=0..4).
        ctx2 = BuildContext(rng=random.Random(0))
        ctx2.pass_index = 0
        for z in range(5):
            ctx2.set((0, 0, z), self.STONE)

        seam2 = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        ctx2.pass_index = 1
        seam2.build(ctx2)

        # (0,0,0) has one solid neighbour: (0,0,1) → south → edge_id
        assert ctx2.blocks[(0, 0, 0)].id == self.EDGE, (
            f"Expected edge block at (0,0,0), got {ctx2.blocks[(0,0,0)].id}"
        )
        # (0,0,4) has one solid neighbour: (0,0,3) → north → edge_id
        assert ctx2.blocks[(0, 0, 4)].id == self.EDGE, (
            f"Expected edge block at (0,0,4), got {ctx2.blocks[(0,0,4)].id}"
        )
        # (0,0,2) — middle cell — has two opposite neighbours → not rewritten
        assert ctx2.blocks[(0, 0, 2)].id == self.STONE, (
            f"Middle cell (0,0,2) should remain stone, got {ctx2.blocks[(0,0,2)].id}"
        )

    def test_seam_ignores_non_target_blocks(self):
        """Blocks not in target_blocks are never rewritten."""
        ctx = BuildContext(rng=random.Random(0))
        ctx.pass_index = 0
        ctx.set((0, 0, 0), "minecraft:dirt")  # not a target
        ctx.set((1, 0, 0), "minecraft:dirt")

        seam = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        ctx.pass_index = 1
        seam.build(ctx)

        assert ctx.blocks[(0, 0, 0)].id == "minecraft:dirt"
        assert ctx.blocks[(1, 0, 0)].id == "minecraft:dirt"

    def test_seam_passes_are_0_and_1(self):
        seam = SeamComponent(
            target_blocks={self.STONE},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )
        assert seam.passes == (0, 1)

    def test_box_corner_cells_become_corner_id(self):
        """Integration: Box(5,1,5) with stone, SeamComponent rewrites corners."""
        box = Box(width=5.0, height=1.0, depth=5.0)
        stone_mat = _single("minecraft:stone")

        comp = ShapeComponent(
            shape=box,
            material=stone_mat,
            transform=Transform.identity(),
            shell_thickness=0.0,
        )
        seam = SeamComponent(
            target_blocks={"minecraft:stone"},
            corner_id=self.CORNER,
            edge_id=self.EDGE,
        )

        ctx = BuildContext(rng=random.Random(0))

        # Pass 0: place all blocks.
        ctx.pass_index = 0
        for c in (comp, seam):
            if 0 in c.passes:
                c.build(ctx)

        # Pass 1: seam rewrite.
        ctx.pass_index = 1
        for c in (comp, seam):
            if 1 in c.passes:
                c.build(ctx)

        # The box occupies y in [0] (height=1). Determine the actual y layer.
        ys = {p[1] for p in ctx.blocks}
        y = min(ys)  # bottom layer

        xs = sorted({p[0] for p in ctx.blocks if p[1] == y})
        zs = sorted({p[2] for p in ctx.blocks if p[1] == y})
        min_x, max_x = xs[0], xs[-1]
        min_z, max_z = zs[0], zs[-1]

        corner_positions = [
            (min_x, y, min_z),
            (max_x, y, min_z),
            (min_x, y, max_z),
            (max_x, y, max_z),
        ]
        for pos in corner_positions:
            assert pos in ctx.blocks, f"Corner position {pos} not in blocks"
            block_id = ctx.blocks[pos].id
            assert block_id == self.CORNER, (
                f"Corner at {pos} should be {self.CORNER}, got {block_id}"
            )
