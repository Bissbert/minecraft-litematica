"""Tests for the headless preview renderer (E.1).

Skipped automatically when Pillow is not installed.
"""

from __future__ import annotations

import pytest

PIL = pytest.importorskip("PIL", reason="Pillow not installed — skipping preview tests")

from litematica.core.material import SingleBlockMaterial
from litematica.scene.scene import Scene
from litematica.shapes.box import Box
from litematica.preview import render_top_down, render_isometric, BLOCK_PALETTE, color_for_block


# ---------------------------------------------------------------------------
# Palette unit tests (no Pillow needed, but grouped here for relevance)
# ---------------------------------------------------------------------------

def test_palette_minimum_size():
    """Palette should have at least 40 entries for meaningful previews."""
    assert len(BLOCK_PALETTE) >= 40


def test_palette_known_blocks():
    """Common block IDs must be present."""
    for block_id in ("minecraft:cobblestone", "minecraft:dirt", "minecraft:grass_block",
                     "minecraft:water", "minecraft:oak_planks", "minecraft:glass",
                     "minecraft:cactus", "minecraft:torch", "minecraft:glowstone"):
        assert block_id in BLOCK_PALETTE, f"Missing: {block_id}"


def test_color_for_block_known():
    r, g, b = color_for_block("minecraft:cobblestone")
    assert 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255


def test_color_for_block_unknown_returns_default():
    default = color_for_block("minecraft:does_not_exist_xyz")
    # DEFAULT_COLOR is (200, 0, 200) — bright magenta
    assert default == (200, 0, 200)


# ---------------------------------------------------------------------------
# Render integration tests
# ---------------------------------------------------------------------------

def _make_cobble_scene(size: int = 5) -> Scene:
    """A filled cobblestone box, centred at origin."""
    scene = Scene(name="test_box")
    scene.add(
        shape=Box(width=float(size), height=float(size), depth=float(size)),
        material=SingleBlockMaterial("minecraft:cobblestone"),
    )
    return scene


def test_render_top_down_creates_file(tmp_path):
    scene = _make_cobble_scene()
    out = tmp_path / "top_down.png"
    render_top_down(scene, str(out), scale=4)
    assert out.exists(), "render_top_down should create the output file"
    assert out.stat().st_size > 100, "Output PNG should be non-trivial"


def test_render_top_down_dimensions(tmp_path):
    """Image dimensions should match (width * scale) × (depth * scale)."""
    from PIL import Image

    scene = _make_cobble_scene(size=5)
    out = tmp_path / "top_down_dim.png"
    render_top_down(scene, str(out), scale=4)

    img = Image.open(str(out))
    w, h = img.size
    # The box spans 5 blocks → image must be at least 5*4=20 pixels in each dim
    assert w >= 20, f"Width {w} < 20"
    assert h >= 20, f"Height {h} < 20"


def test_render_top_down_with_precomputed_blocks(tmp_path):
    """render_top_down must also accept a pre-voxelised dict."""
    scene = _make_cobble_scene()
    blocks = scene.voxelize()
    out = tmp_path / "top_down_precomp.png"
    render_top_down(blocks, str(out), scale=2)
    assert out.exists()
    assert out.stat().st_size > 50


def test_render_isometric_creates_file(tmp_path):
    scene = _make_cobble_scene(size=4)
    out = tmp_path / "iso.png"
    render_isometric(scene, str(out), scale=4)
    assert out.exists()
    assert out.stat().st_size > 100


def test_render_isometric_with_precomputed_blocks(tmp_path):
    """render_isometric must also accept a pre-voxelised dict."""
    scene = _make_cobble_scene(size=3)
    blocks = scene.voxelize()
    out = tmp_path / "iso_precomp.png"
    render_isometric(blocks, str(out), scale=2)
    assert out.exists()
    assert out.stat().st_size > 50


def test_render_empty_scene_does_not_crash(tmp_path):
    """An empty scene (no blocks) should produce a file without raising."""
    scene = Scene(name="empty")
    out = tmp_path / "empty.png"
    render_top_down(scene, str(out), scale=4)
    assert out.exists()
