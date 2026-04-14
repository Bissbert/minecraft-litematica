"""End-to-end cactus farm tests on the new component-based pipeline."""

from litematica.scene.scene import Scene
from litematica.templates.farms.cactus_channel import CactusFarm


def _block_ids(blocks):
    return {b.id for b in blocks.values()}


def test_channel_mode_builds_scene_with_expected_blocks():
    farm = CactusFarm("channel", 10, 10, 1, "test_channel")
    scene = farm.build()

    assert isinstance(scene, Scene)
    assert len(scene.components) > 0

    blocks = scene.voxelize()
    assert len(blocks) > 0

    ids = _block_ids(blocks)
    assert "minecraft:cactus" in ids
    assert "minecraft:water" in ids
    assert "minecraft:cobblestone" in ids
    assert "minecraft:chest" in ids
    assert "minecraft:composter" in ids
    assert "minecraft:hopper" in ids
    assert "minecraft:glass_pane" in ids


def test_channel_mode_chest_is_at_se_corner():
    farm = CactusFarm("channel", 10, 10, 1, "test_chest_pos")
    blocks = farm.build().voxelize()

    # The chest sits one east of the hopper column at the SE corner z.
    chest_col = farm.width + 2
    chest_z = farm.depth
    chest_y = (farm._t6_struct_y_for_layer(0) + 1) - 3  # water_y_base - 3
    bs = blocks.get((chest_col, chest_y, chest_z))
    assert bs is not None
    assert bs.id == "minecraft:chest"


def test_split_multilayer_has_two_chests_and_more_blocks():
    farm = CactusFarm("split", 12, 12, 2, "test_split_2L")
    scene = farm.build()
    blocks = scene.voxelize()

    chest_count = sum(1 for b in blocks.values() if b.id == "minecraft:chest")
    assert chest_count == 2

    cactus_count = sum(1 for b in blocks.values() if b.id == "minecraft:cactus")
    # Two cactus layers should at least double a single layer's count.
    single = CactusFarm("split", 12, 12, 1, "tmp")
    single_cactus = sum(
        1 for b in single.build().voxelize().values() if b.id == "minecraft:cactus"
    )
    assert cactus_count >= single_cactus * 2


def test_glass_pane_connection_pass_runs():
    """Pane component should re-emit glass panes via the multi-pass system."""
    farm = CactusFarm("channel", 10, 10, 1, "test_panes")
    blocks = farm.build().voxelize()

    panes = [b for b in blocks.values() if b.id == "minecraft:glass_pane"]
    assert len(panes) > 0
    # All panes should carry the four directional connection properties
    # (set during pass 1 even when the value is "false").
    for pane in panes:
        keys = {k for k, _ in pane.properties}
        assert {"north", "south", "east", "west"} <= keys


def test_save_writes_litematic_file(tmp_path):
    farm = CactusFarm("channel", 8, 8, 1, "io_test")
    out = farm.save(tmp_path)
    assert out.exists()
    assert out.suffix == ".litematic"
    assert out.stat().st_size > 0
