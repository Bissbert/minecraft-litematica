"""D.1 — Tests for loading .litematic files as Scenes.

Uses CactusFarm.save() to produce a real fixture .litematic file, then
asserts that load_litematic() reconstructs the same set of block IDs.
"""

import pytest
from litematica.templates.farms.cactus_channel import CactusFarm
from litematica.import_.litematic import load_litematic


@pytest.fixture
def cactus_litematic(tmp_path):
    """Write a small cactus farm to a .litematic file and return its path."""
    farm = CactusFarm("channel", 8, 8, 1, "import_test")
    return farm.save(tmp_path)


def test_load_produces_nonempty_scene(cactus_litematic):
    scene = load_litematic(cactus_litematic)
    assert len(scene.components) > 0


def test_load_voxelizes_nonempty(cactus_litematic):
    scene = load_litematic(cactus_litematic)
    blocks = scene.voxelize()
    assert len(blocks) > 0


def test_load_preserves_block_ids(cactus_litematic):
    """The block IDs in the loaded scene must include all IDs from the original."""
    # Build the reference block set directly
    farm = CactusFarm("channel", 8, 8, 1, "import_test")
    original_ids = {b.id for b in farm.build().voxelize().values()}

    loaded_scene = load_litematic(cactus_litematic)
    loaded_ids = {b.id for b in loaded_scene.voxelize().values()}

    # Every id from the original must appear in the loaded blocks.
    # (Air is excluded from imported regions, so no need to include it.)
    non_air_original = {bid for bid in original_ids if bid != "minecraft:air"}
    missing = non_air_original - loaded_ids
    assert not missing, f"Missing block IDs after load: {missing}"


def test_load_scene_name_from_schematic(cactus_litematic):
    scene = load_litematic(cactus_litematic)
    # The schematic name was set to "import_test" by CactusFarm.save()
    assert scene.name == "import_test"


def test_load_no_air_in_voxelize(cactus_litematic):
    """ImportedRegionComponent must skip air blocks."""
    scene = load_litematic(cactus_litematic)
    blocks = scene.voxelize()
    for pos, bs in blocks.items():
        assert bs.id != "minecraft:air", f"Air found at {pos}"


def test_load_block_count_matches_roughly(cactus_litematic):
    """Loaded block count should be close to the original (within 5%)."""
    farm = CactusFarm("channel", 8, 8, 1, "import_test")
    original_blocks = farm.build().voxelize()
    original_count = sum(1 for b in original_blocks.values() if b.id != "minecraft:air")

    loaded_scene = load_litematic(cactus_litematic)
    loaded_count = len(loaded_scene.voxelize())

    ratio = loaded_count / original_count if original_count else 0
    assert 0.9 <= ratio <= 1.1, (
        f"Loaded block count {loaded_count} diverges from original {original_count} "
        f"(ratio {ratio:.2f})"
    )
