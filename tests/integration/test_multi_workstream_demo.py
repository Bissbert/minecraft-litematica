"""End-to-end integration demo exercising every workstream (issue #27).

Workstream coverage:
  A  — vectorized voxelization at scale (Sphere.voxelize)
  B  — LayeredMaterial + surface normals via ctx.normals
  C  — Sweep (path/profile), LinearArray
  D  — StampComponent (litematic stamp), multi-region export, import round-trip
  E  — headless preview renderer, lighting / spawn-spot analysis
  F  — LayerStack Y-layout DSL powering the cactus farm

All PIL-dependent assertions are guarded with ``pytest.importorskip``.
"""

from __future__ import annotations

import pytest

from litematica.analysis import find_dark_spawn_spots
from litematica.core.component import BuildContext, ShapeComponent, StampComponent
from litematica.core.material import SingleBlockMaterial
from litematica.export.litematic import export_scene
from litematica.import_.litematic import load_litematic
from litematica.materials.smart import LayeredMaterial
from litematica.operations.array import LinearArray
from litematica.scene.scene import Scene
from litematica.shapes import Box, Sphere
from litematica.shapes.sweep import Path, Sweep
from litematica.templates.farms.cactus_channel import CactusFarm


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _ids(blocks):
    return {bs.id for bs in blocks.values()}


# ---------------------------------------------------------------------------
# Demo test
# ---------------------------------------------------------------------------


def test_multi_workstream_demo(tmp_path):
    """Single end-to-end scenario spanning all six workstreams."""

    # ------------------------------------------------------------------
    # A — vectorized voxelization at scale
    # ------------------------------------------------------------------
    sphere = Sphere(radius=15.0)
    blocks_via_batch = list(sphere.voxelize())
    assert len(blocks_via_batch) > 1000, (
        f"Vectorized voxelization produced only {len(blocks_via_batch)} blocks "
        "(expected > 1000 for a radius-15 sphere)"
    )

    # ------------------------------------------------------------------
    # B — smart materials (LayeredMaterial) with surface normals
    #
    # ShapeComponent stores normals in ctx.normals when pass_normals=True
    # but does not auto-forward them to select_block; callers retrieve
    # normals from the context.  We build the scene and then verify that
    # normals were captured and that LayeredMaterial produces the correct
    # block for the topmost voxel.
    # ------------------------------------------------------------------
    layered = LayeredMaterial(
        top=SingleBlockMaterial("minecraft:grass_block"),
        side=SingleBlockMaterial("minecraft:dirt"),
        bottom=SingleBlockMaterial("minecraft:stone"),
    )

    scene = Scene(name="multi_demo")

    sphere_comp = ShapeComponent(
        shape=sphere,
        material=SingleBlockMaterial("minecraft:dirt"),   # placeholder; normals checked below
        pass_normals=True,
        shell_thickness=1.0,
    )
    scene.add_component(sphere_comp)

    # Verify normals API independently on a fresh context.
    ctx_normals = BuildContext()
    sphere_comp.build(ctx_normals)
    assert ctx_normals.normals, "pass_normals=True must populate ctx.normals"
    top_pos = max(ctx_normals.blocks.keys(), key=lambda p: p[1])
    top_normal = ctx_normals.normals.get(top_pos)
    assert top_normal is not None
    top_block = layered.select_block(
        (float(top_pos[0]), float(top_pos[1]), float(top_pos[2])),
        normal=top_normal,
    )
    assert top_block.id == "minecraft:grass_block", (
        f"Topmost sphere voxel with normal {top_normal} should be grass_block, "
        f"got {top_block.id}"
    )

    # ------------------------------------------------------------------
    # C — Sweep (path+profile) and LinearArray
    # ------------------------------------------------------------------
    arch = Sweep(
        Box(width=1, height=1, depth=0.5),
        Path([(20, 0, 0), (20, 5, 0), (25, 5, 0)]),
    )
    scene.add_component(
        ShapeComponent(
            shape=arch,
            material=SingleBlockMaterial("minecraft:cobblestone"),
        )
    )

    grid = LinearArray(Box(1, 1, 1), count=3, offset=(0, 0, 5))
    scene.add_component(
        ShapeComponent(
            shape=grid,
            material=SingleBlockMaterial("minecraft:oak_planks"),
        )
    )

    # ------------------------------------------------------------------
    # D.1 — Build and stamp the cactus farm (F — LayerStack powers it)
    # ------------------------------------------------------------------
    farm_path = CactusFarm("channel", 8, 8, 1, "demo_farm").save(tmp_path)
    assert farm_path.exists() and farm_path.stat().st_size > 0

    scene.add_component(StampComponent(path=str(farm_path), offset=(40, 0, 0)))

    # ------------------------------------------------------------------
    # Voxelize the full scene and assert expected block IDs
    # ------------------------------------------------------------------
    blocks = scene.voxelize()
    assert len(blocks) > 5000, (
        f"Expected > 5000 blocks in the combined scene, got {len(blocks)}"
    )

    ids = _ids(blocks)
    assert "minecraft:cobblestone" in ids, "Sweep arch should produce cobblestone (C)"
    assert "minecraft:oak_planks" in ids, "LinearArray should produce oak_planks (C)"
    assert "minecraft:cactus" in ids, "StampComponent should inject cactus farm blocks (D)"
    # Sphere contributes dirt (its placeholder material) — confirms A
    assert "minecraft:dirt" in ids, "Sphere voxelization should produce dirt (A)"

    # ------------------------------------------------------------------
    # E.2 — lighting / spawn-spot analysis
    # ------------------------------------------------------------------
    dark = find_dark_spawn_spots(blocks)
    assert isinstance(dark, list), "find_dark_spawn_spots must return a list"

    # ------------------------------------------------------------------
    # D.3 — multi-region export
    # ------------------------------------------------------------------
    out_lit = tmp_path / "demo.litematic"
    export_scene(scene, str(out_lit), multi_region=True)
    assert out_lit.exists() and out_lit.stat().st_size > 0, (
        "Multi-region export must produce a non-empty .litematic file"
    )

    # ------------------------------------------------------------------
    # D.1 — round-trip through the litematic importer
    # ------------------------------------------------------------------
    reloaded = load_litematic(out_lit)
    reloaded_blocks = reloaded.voxelize()
    assert len(reloaded_blocks) > 0, (
        "Re-loaded scene must produce at least some blocks"
    )

    # ------------------------------------------------------------------
    # E.1 — headless preview renderer (requires Pillow)
    # ------------------------------------------------------------------
    PIL = pytest.importorskip("PIL", reason="Pillow not installed; skipping preview test")
    from litematica.preview import render_top_down

    out_png = tmp_path / "demo.png"
    render_top_down(scene, str(out_png))
    assert out_png.exists() and out_png.stat().st_size > 0, (
        "render_top_down must produce a non-empty PNG file"
    )
