"""Tests for BuildContext, Component, and ShapeComponent."""

import random

from litematica.core.component import (
    BuildContext,
    FunctionComponent,
    ShapeComponent,
)
from litematica.core.material import SingleBlockMaterial
from litematica.core.types import BlockState
from litematica.shapes import Box


def test_buildcontext_set_and_get():
    ctx = BuildContext()
    ctx.set((1, 2, 3), BlockState("minecraft:stone"))
    assert ctx.has((1, 2, 3))
    bs = ctx.get((1, 2, 3))
    assert bs is not None
    assert bs.id == "minecraft:stone"
    assert ctx.get_id((1, 2, 3)) == "minecraft:stone"
    assert ctx.get_id((9, 9, 9)) == "minecraft:air"


def test_buildcontext_set_coerces_str():
    ctx = BuildContext()
    ctx.set((0, 0, 0), "minecraft:cobblestone")
    bs = ctx.get((0, 0, 0))
    assert isinstance(bs, BlockState)
    assert bs.id == "minecraft:cobblestone"


def test_buildcontext_neighbors_returns_six_directions():
    ctx = BuildContext()
    ctx.set((1, 0, 0), BlockState("minecraft:east_block"))
    ctx.set((-1, 0, 0), BlockState("minecraft:west_block"))
    nb = ctx.neighbors((0, 0, 0))
    assert set(nb.keys()) == {"north", "south", "east", "west", "up", "down"}
    assert nb["east"].id == "minecraft:east_block"
    assert nb["west"].id == "minecraft:west_block"
    assert nb["north"] is None


def test_buildcontext_is_connectable():
    ctx = BuildContext()
    ctx.set((1, 0, 0), BlockState("minecraft:cobblestone"))
    ctx.set((0, 0, 1), BlockState("minecraft:dirt"))
    conns = ctx.is_connectable((0, 0, 0), {"minecraft:cobblestone"})
    assert conns == {"north": False, "south": False, "east": True, "west": False}


def test_shape_component_writes_blockstates():
    box = Box(width=2.0, height=2.0, depth=2.0)
    mat = SingleBlockMaterial(block_id="minecraft:stone")
    comp = ShapeComponent(shape=box, material=mat)
    ctx = BuildContext(rng=random.Random(0))
    comp.build(ctx)
    assert len(ctx.blocks) > 0
    for bs in ctx.blocks.values():
        assert isinstance(bs, BlockState)
        assert bs.id == "minecraft:stone"


def test_function_component_runs_in_declared_passes():
    log: list[int] = []

    def fn0(ctx):
        log.append(ctx.pass_index)
        ctx.set((0, 0, 0), "minecraft:stone")

    def fn1(ctx):
        log.append(ctx.pass_index)
        existing = ctx.get_id((0, 0, 0))
        ctx.set((0, 0, 0), f"saw:{existing}")

    c0 = FunctionComponent(fn0, passes=(0,))
    c1 = FunctionComponent(fn1, passes=(1,))

    # Manually drive both passes against a shared context.
    ctx = BuildContext()
    for pass_index in (0, 1):
        ctx.pass_index = pass_index
        for c in (c0, c1):
            if pass_index in c.passes:
                c.build(ctx)

    assert log == [0, 1]
    assert ctx.get_id((0, 0, 0)) == "saw:minecraft:stone"
