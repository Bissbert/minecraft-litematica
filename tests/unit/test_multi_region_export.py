"""D.3 — Tests for multi-region export.

Builds a scene with two boxes 100 blocks apart and verifies that
export_scene(..., multi_region=True) creates 2 separate regions in the
.litematic file.
"""

import pytest
from litemapy import Schematic

from litematica.scene.scene import Scene
from litematica.shapes.box import Box
from litematica.materials.presets import get_preset
from litematica.core.transform import Transform
from litematica.export.litematic import export_scene, _find_clusters


# ---------------------------------------------------------------------------
# Cluster detection unit tests
# ---------------------------------------------------------------------------

def test_find_clusters_single_blob():
    positions = {(0, 0, 0), (1, 0, 0), (0, 1, 0)}
    clusters = _find_clusters(positions)
    assert len(clusters) == 1
    assert clusters[0] == positions


def test_find_clusters_two_separate_blobs():
    blob_a = {(0, 0, 0), (1, 0, 0)}
    blob_b = {(100, 0, 0), (101, 0, 0)}
    clusters = _find_clusters(blob_a | blob_b)
    assert len(clusters) == 2


def test_find_clusters_empty():
    assert _find_clusters(set()) == []


# ---------------------------------------------------------------------------
# Integration: two distant boxes → two regions
# ---------------------------------------------------------------------------

@pytest.fixture
def two_box_scene():
    """Scene with two small boxes 100 blocks apart on the X axis."""
    stone = get_preset("plain")  # minecraft:stone or similar solid preset
    scene = Scene(name="two_boxes", author="test")
    # Box A centred at x=5
    scene.add(Box(5, 5, 5), stone, Transform.translation(0, 0, 0))
    # Box B centred at x=115 (100 blocks gap)
    scene.add(Box(5, 5, 5), stone, Transform.translation(110, 0, 0))
    return scene


def test_two_boxes_export_two_regions(two_box_scene, tmp_path):
    out = str(tmp_path / "multi.litematic")
    export_scene(two_box_scene, out, multi_region=True)

    schem = Schematic.load(out)
    assert len(schem.regions) == 2, (
        f"Expected 2 regions, got {len(schem.regions)}: {list(schem.regions.keys())}"
    )


def test_two_boxes_region_names(two_box_scene, tmp_path):
    out = str(tmp_path / "named.litematic")
    export_scene(two_box_scene, out, multi_region=True)

    schem = Schematic.load(out)
    for key in schem.regions:
        assert key.startswith("region_"), f"Unexpected region name: {key}"


def test_single_region_fallback_when_not_sparse(tmp_path):
    """A single contiguous box should fall back to one region even with multi_region=True."""
    stone = get_preset("plain")
    scene = Scene(name="one_box")
    scene.add(Box(10, 10, 10), stone)

    out = str(tmp_path / "single.litematic")
    export_scene(scene, out, multi_region=True)

    schem = Schematic.load(out)
    # One blob → no split → should be 1 region
    assert len(schem.regions) == 1


def test_default_export_still_single_region(two_box_scene, tmp_path):
    """Default export (multi_region=False) must always produce one region."""
    out = str(tmp_path / "default.litematic")
    export_scene(two_box_scene, out)

    schem = Schematic.load(out)
    assert len(schem.regions) == 1


def test_multi_region_blocks_complete(two_box_scene, tmp_path):
    """All blocks from the scene must appear in the multi-region output."""
    original_blocks = two_box_scene.voxelize()
    out = str(tmp_path / "complete.litematic")
    export_scene(two_box_scene, out, multi_region=True)

    schem = Schematic.load(out)

    loaded_count = 0
    for region in schem.regions.values():
        for (rx, ry, rz) in region.block_positions():
            if region[rx, ry, rz].id != "minecraft:air":
                loaded_count += 1

    non_air = sum(1 for b in original_blocks.values() if b.id != "minecraft:air")
    assert loaded_count == non_air, (
        f"Block count mismatch: exported {loaded_count}, original {non_air}"
    )
