"""Scene multi-pass execution: pass-1 components see pass-0 output."""

from litematica.core.component import FunctionComponent
from litematica.scene.scene import Scene


def test_scene_runs_passes_in_order_and_shares_state():
    """Pass 1 component should observe blocks placed during pass 0."""

    def place_stone(ctx):
        ctx.set((0, 0, 0), "minecraft:stone")
        ctx.set((1, 0, 0), "minecraft:stone")

    def upgrade_to_marker(ctx):
        # Read what pass 0 placed and rewrite each cell with a marker.
        for pos in [(0, 0, 0), (1, 0, 0)]:
            assert ctx.get_id(pos) == "minecraft:stone"
            ctx.set(pos, "minecraft:diamond_block")

    scene = Scene(name="multipass-test")
    scene.add_component(FunctionComponent(place_stone, passes=(0,)))
    scene.add_component(FunctionComponent(upgrade_to_marker, passes=(1,)))

    blocks = scene.voxelize()
    assert blocks[(0, 0, 0)].id == "minecraft:diamond_block"
    assert blocks[(1, 0, 0)].id == "minecraft:diamond_block"


def test_scene_voxelize_is_cached_until_invalidated():
    scene = Scene(name="cache-test")
    scene.add_component(
        FunctionComponent(lambda ctx: ctx.set((0, 0, 0), "minecraft:stone"))
    )
    a = scene.voxelize()
    b = scene.voxelize()
    assert a is b  # same dict instance from the cache

    scene.add_component(
        FunctionComponent(lambda ctx: ctx.set((1, 0, 0), "minecraft:dirt"))
    )
    c = scene.voxelize()
    assert c is not a
    assert (1, 0, 0) in c


def test_within_pass_components_see_earlier_writes():
    def first(ctx):
        ctx.set((0, 0, 0), "minecraft:stone")

    def second(ctx):
        # Same pass — second runs after first in component order.
        assert ctx.get_id((0, 0, 0)) == "minecraft:stone"
        ctx.set((0, 1, 0), "minecraft:dirt")

    scene = Scene(name="within-pass")
    scene.add_component(FunctionComponent(first, passes=(0,)))
    scene.add_component(FunctionComponent(second, passes=(0,)))
    blocks = scene.voxelize()
    assert blocks[(0, 0, 0)].id == "minecraft:stone"
    assert blocks[(0, 1, 0)].id == "minecraft:dirt"
