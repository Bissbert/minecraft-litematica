"""D.2 — Tests for StampComponent.

Uses CactusFarm.save() to produce a real fixture, then stamps it twice
into a Scene with different offsets and verifies both copies are present.
"""

import pytest
from litematica.templates.farms.cactus_channel import CactusFarm
from litematica.core.component import StampComponent
from litematica.scene.scene import Scene


@pytest.fixture
def cactus_litematic(tmp_path):
    farm = CactusFarm("channel", 8, 8, 1, "stamp_test")
    return farm.save(tmp_path)


def test_stamp_single_places_blocks(cactus_litematic):
    """A single stamp should produce a non-empty voxelization."""
    scene = Scene(name="stamp_single")
    scene.add_component(StampComponent(str(cactus_litematic)))
    blocks = scene.voxelize()
    assert len(blocks) > 0


def test_two_stamps_with_different_offsets(cactus_litematic):
    """Two stamps 50 blocks apart should together have ~2x a single stamp's blocks."""
    # Get single-stamp block count
    single = Scene(name="single")
    single.add_component(StampComponent(str(cactus_litematic), offset=(0, 0, 0)))
    single_count = len(single.voxelize())

    # Two stamps with a large offset so they don't overlap
    dual = Scene(name="dual")
    dual.add_component(StampComponent(str(cactus_litematic), offset=(0, 0, 0)))
    dual.add_component(StampComponent(str(cactus_litematic), offset=(50, 0, 0)))
    dual_blocks = dual.voxelize()
    dual_count = len(dual_blocks)

    # Should be approximately 2x (allow small overlap/rounding)
    assert dual_count >= single_count * 1.8, (
        f"Expected ~{2 * single_count} blocks, got {dual_count}"
    )


def test_both_copies_present(cactus_litematic):
    """Blocks from both stamp offsets must appear in the voxelized result."""
    scene = Scene(name="both_copies")
    scene.add_component(StampComponent(str(cactus_litematic), offset=(0, 0, 0)))
    scene.add_component(StampComponent(str(cactus_litematic), offset=(50, 0, 0)))
    blocks = scene.voxelize()

    # The first copy should have blocks at small x; the second at x ≈ 50+
    xs = [p[0] for p in blocks]
    assert min(xs) < 10, "First stamp copy not found at low x"
    assert max(xs) >= 50, "Second stamp copy not found at x≥50"


def test_stamp_rotation_90(cactus_litematic):
    """A 90-degree rotated stamp must produce blocks at different coordinates."""
    unrotated = Scene(name="unrotated")
    unrotated.add_component(StampComponent(str(cactus_litematic), rotation=0))

    rotated = Scene(name="rotated")
    rotated.add_component(StampComponent(str(cactus_litematic), rotation=90))

    unrot_blocks = unrotated.voxelize()
    rot_blocks = rotated.voxelize()

    # Both should have blocks
    assert len(unrot_blocks) > 0
    assert len(rot_blocks) > 0

    # The coordinate extents should differ (rotation transposes x and z)
    def bbox(blocks):
        xs = [p[0] for p in blocks]
        zs = [p[2] for p in blocks]
        return (max(xs) - min(xs), max(zs) - min(zs))

    ur_w, ur_l = bbox(unrot_blocks)
    r_w, r_l = bbox(rot_blocks)

    # After 90° rotation x-extent and z-extent should swap
    assert abs(ur_w - r_l) <= 2, f"x-extent {ur_w} != rotated z-extent {r_l}"
    assert abs(ur_l - r_w) <= 2, f"z-extent {ur_l} != rotated x-extent {r_w}"


def test_stamp_no_air_blocks(cactus_litematic):
    """StampComponent must skip air blocks (they would erase placed blocks)."""
    scene = Scene(name="no_air")
    scene.add_component(StampComponent(str(cactus_litematic)))
    blocks = scene.voxelize()
    for pos, bs in blocks.items():
        assert bs.id != "minecraft:air", f"Air found at {pos}"


def test_stamp_cache_reuse(cactus_litematic):
    """Multiple StampComponents pointing to the same path share the cache."""
    from litematica.core.component import _STAMP_CACHE
    _STAMP_CACHE.clear()

    scene = Scene(name="cached")
    path_str = str(cactus_litematic)
    scene.add_component(StampComponent(path_str, offset=(0, 0, 0)))
    scene.add_component(StampComponent(path_str, offset=(50, 0, 0)))
    scene.voxelize()

    # After voxelizing, the cache should have exactly one entry for this path
    matching = [(k, v) for k, v in _STAMP_CACHE.items() if k[0] == path_str]
    assert len(matching) == 1, "Expected exactly one cache entry per (path, mtime)"
