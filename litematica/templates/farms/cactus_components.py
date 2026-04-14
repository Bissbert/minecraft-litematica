"""Reusable cactus-farm components.

Each component contributes one slice of the cactus farm (cobble cascade,
water source line, pedestals, panes, hopper chain, signs, walls, torches)
through the framework's :class:`~litematica.core.component.Component` API.
The orchestrating :class:`CactusFarm` (in :mod:`cactus_channel`) constructs
them with the precomputed Y-values and parity helpers from its tier math —
the components themselves stay agnostic of farm-wide layout.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Set, Tuple

from ...core.component import BuildContext, Component
from ...core.types import BlockState, Vec3Int


# ---------------------------------------------------------------------------
# Shared block constants
# ---------------------------------------------------------------------------

COBBLESTONE = BlockState("minecraft:cobblestone")
SAND = BlockState("minecraft:sand")
CACTUS = BlockState("minecraft:cactus", age="0")
WATER = BlockState("minecraft:water", level="0")
COMPOSTER = BlockState("minecraft:composter", level="0")
OAK_WALL_SIGN_WEST = BlockState(
    "minecraft:oak_wall_sign", facing="west", waterlogged="false"
)

CONNECTABLE: Set[str] = {
    "minecraft:glass",
    "minecraft:glass_pane",
    "minecraft:cobblestone",
}


def hopper(facing: str) -> BlockState:
    return BlockState("minecraft:hopper", facing=facing, enabled="true")


def chest(facing: str) -> BlockState:
    return BlockState("minecraft:chest", facing=facing, type="single")


def glass_pane(**connections: str) -> BlockState:
    return BlockState("minecraft:glass_pane", **connections)


# (x, z) -> bool — encapsulates "is this a cactus / pane cell?"
ParityFn = Callable[[int, int], bool]


# ---------------------------------------------------------------------------
# Cascade floor + water source
# ---------------------------------------------------------------------------


@dataclass
class CobbleCascadeFloor(Component):
    """Stepped cobblestone floor for one cascade layer.

    Each ``tier_size`` columns drop one block in Y, so water released at the
    tier-0 source line cascades east through the layer.
    """

    width: int
    depth: int
    t6_struct_y: int
    max_offset: int
    tier_size: int

    def build(self, ctx: BuildContext) -> None:
        for x in range(1, self.width + 1):
            tier = min(max(0, (x - 1) // self.tier_size), self.max_offset)
            sy = self.t6_struct_y + (self.max_offset - tier)
            for z in range(1, self.depth + 1):
                ctx.set((x, sy, z), COBBLESTONE)


@dataclass
class WaterSourceLine(Component):
    """A single line of water source blocks at constant ``y``."""

    x: int
    y: int
    z_min: int
    z_max: int

    def build(self, ctx: BuildContext) -> None:
        for z in range(self.z_min, self.z_max + 1):
            ctx.set((self.x, self.y, z), WATER)


# ---------------------------------------------------------------------------
# Cactus pedestals + glass panes
# ---------------------------------------------------------------------------


@dataclass
class CactusPedestals(Component):
    """Cobble + sand + cactus stack on each ``cactus_parity_fn(x, z)`` cell."""

    width: int
    depth: int
    y_cf: int
    parity_fn: ParityFn

    def build(self, ctx: BuildContext) -> None:
        y_sand = self.y_cf + 1
        y_cactus = self.y_cf + 2
        for x in range(1, self.width + 1):
            for z in range(1, self.depth + 1):
                if self.parity_fn(x, z):
                    ctx.set((x, self.y_cf, z), COBBLESTONE)
                    ctx.set((x, y_sand, z), SAND)
                    ctx.set((x, y_cactus, z), CACTUS)


@dataclass
class GlassPaneCheckerboard(Component):
    """Glass panes on pane-parity cells with connection state in pass 1.

    Pass 0 places the panes (with no connection properties) and records
    their positions in ``ctx.metadata`` under a per-instance key. Pass 1
    re-emits each pane with ``north/south/east/west`` set from
    :meth:`BuildContext.is_connectable` against neighbors that previous
    components already placed.
    """

    width: int
    depth: int
    y_pane: int
    parity_fn: ParityFn

    def __post_init__(self) -> None:
        self._metadata_key = f"glass_pane_positions_{id(self)}"

    @property
    def passes(self) -> Tuple[int, ...]:
        return (0, 1)

    def build(self, ctx: BuildContext) -> None:
        if ctx.pass_index == 0:
            positions: List[Vec3Int] = []
            base = glass_pane()
            for x in range(1, self.width + 1):
                for z in range(1, self.depth + 1):
                    if self.parity_fn(x, z):
                        pos: Vec3Int = (x, self.y_pane, z)
                        ctx.set(pos, base)
                        positions.append(pos)
            ctx.metadata[self._metadata_key] = positions
            return

        positions = ctx.metadata.get(self._metadata_key, [])
        for pos in positions:
            conns = ctx.is_connectable(pos, CONNECTABLE)
            ctx.set(
                pos,
                glass_pane(
                    north="true" if conns["north"] else "false",
                    south="true" if conns["south"] else "false",
                    east="true" if conns["east"] else "false",
                    west="true" if conns["west"] else "false",
                ),
            )


# ---------------------------------------------------------------------------
# Item collection (hoppers, composter, chest)
# ---------------------------------------------------------------------------


@dataclass
class HopperChainChannel(Component):
    """Single south-flowing hopper chain → composter → chest at the SE corner."""

    col: int
    hy: int
    cy: int
    oy: int
    depth: int

    def build(self, ctx: BuildContext) -> None:
        for z in range(1, self.depth):
            ctx.set((self.col, self.hy, z), hopper("south"))
        ctx.set((self.col, self.hy, self.depth), hopper("down"))
        ctx.set((self.col, self.cy, self.depth), COMPOSTER)
        ctx.set((self.col, self.oy, self.depth), hopper("east"))
        ctx.set((self.col + 1, self.oy, self.depth), chest("east"))


@dataclass
class HopperChainSplit(Component):
    """Mirrored hopper chains meeting at the middle z (two composters + chests)."""

    col: int
    hy: int
    cy: int
    oy: int
    depth: int

    def build(self, ctx: BuildContext) -> None:
        mid_n = self.depth // 2
        mid_s = mid_n + 1

        for z in range(1, mid_n):
            ctx.set((self.col, self.hy, z), hopper("south"))
        ctx.set((self.col, self.hy, mid_n), hopper("down"))

        for z in range(mid_s + 1, self.depth + 1):
            ctx.set((self.col, self.hy, z), hopper("north"))
        ctx.set((self.col, self.hy, mid_s), hopper("down"))

        for z in (mid_n, mid_s):
            ctx.set((self.col, self.cy, z), COMPOSTER)
            ctx.set((self.col, self.oy, z), hopper("east"))
            ctx.set((self.col + 1, self.oy, z), chest("east"))


@dataclass
class ChannelSignRow(Component):
    """Wall signs across the hopper column at one layer's tier-6 water Y."""

    col: int
    y_water: int
    depth: int

    def build(self, ctx: BuildContext) -> None:
        for z in range(1, self.depth + 1):
            ctx.set((self.col, self.y_water, z), OAK_WALL_SIGN_WEST)


# ---------------------------------------------------------------------------
# Walls + torches
# ---------------------------------------------------------------------------


@dataclass
class PerimeterWalls(Component):
    """Stepped cobblestone perimeter spanning all layers."""

    width: int
    depth: int
    total_x: int
    total_z: int
    layers: int
    max_offset: int
    tier_size: int
    base_water_y: int
    stride: int
    chest_zs: Set[int]
    chest_y: int

    def _t6_struct_y(self, layer_index: int) -> int:
        return (self.base_water_y - 1) + layer_index * self.stride

    def _tier_of_x(self, x: int) -> int:
        return min(max(0, (x - 1) // self.tier_size), self.max_offset)

    def build(self, ctx: BuildContext) -> None:
        top_pane_y = self._t6_struct_y(self.layers - 1) + self.max_offset + 5

        # East wall: solid from chest_y to top, minus chest cells.
        for z in range(0, self.total_z):
            for y in range(self.chest_y, top_pane_y + 1):
                if y == self.chest_y and z in self.chest_zs:
                    continue
                ctx.set((self.total_x - 1, y, z), COBBLESTONE)

        for i in range(self.layers):
            t6_struct = self._t6_struct_y(i)
            y_pane_i = t6_struct + self.max_offset + 5
            t0_water = t6_struct + self.max_offset + 1

            # West wall (tier 0 water Y up to pane).
            for z in range(0, self.total_z):
                for y in range(t0_water, y_pane_i + 1):
                    ctx.set((0, y, z), COBBLESTONE)

            # North/south walls stepped per tier.
            for x in range(0, self.total_x):
                tier = self._tier_of_x(max(1, min(self.width, x)))
                wy = t6_struct + (self.max_offset - tier) + 1
                for y in range(wy, y_pane_i + 1):
                    ctx.set((x, y, 0), COBBLESTONE)
                    ctx.set((x, y, self.total_z - 1), COBBLESTONE)

        # Vertical infill at the waterfall column so upper-layer water can't
        # spread sideways into z=0 / z=total_z-1 between layers.
        col = self.width + 1
        tier = self._tier_of_x(col)
        wy_layer0 = self._t6_struct_y(0) + (self.max_offset - tier) + 1
        for y in range(wy_layer0, top_pane_y + 1):
            ctx.set((col, y, 0), COBBLESTONE)
            ctx.set((col, y, self.total_z - 1), COBBLESTONE)


@dataclass
class PerimeterTorches(Component):
    """Wall torches inside each perimeter wall at every layer's pane Y."""

    width: int
    depth: int
    layers: int
    max_offset: int
    base_water_y: int
    stride: int
    torch_step: int

    def build(self, ctx: BuildContext) -> None:
        torch_w = BlockState("minecraft:wall_torch", facing="east")
        torch_n = BlockState("minecraft:wall_torch", facing="south")
        torch_s = BlockState("minecraft:wall_torch", facing="north")
        torch_e = BlockState("minecraft:wall_torch", facing="west")

        for k in range(self.layers):
            t6_struct = (self.base_water_y - 1) + k * self.stride
            y = t6_struct + self.max_offset + 5  # y_pane for this layer
            for z in range(2, self.depth + 1, self.torch_step):
                ctx.set((1, y, z), torch_w)
                ctx.set((self.width + 1, y, z), torch_e)
            for x in range(2, self.width + 1, self.torch_step):
                ctx.set((x, y, 1), torch_n)
                ctx.set((x, y, self.depth), torch_s)


@dataclass
class InteriorTorches(Component):
    """Pedestal-attached interior torches at each layer's y_cf level."""

    width: int
    depth: int
    layers: int
    max_offset: int
    base_water_y: int
    stride: int
    torch_step: int
    cactus_parity_fn: ParityFn
    pane_parity_fn: ParityFn

    def build(self, ctx: BuildContext) -> None:
        face_of_delta = {
            (1, 0): "west",
            (-1, 0): "east",
            (0, 1): "north",
            (0, -1): "south",
        }

        for k in range(self.layers):
            t6_struct = (self.base_water_y - 1) + k * self.stride
            y_cf_k = t6_struct + self.max_offset + 2
            for x_base in range(self.torch_step, self.width, self.torch_step):
                for z_base in range(self.torch_step, self.depth, self.torch_step):
                    x, z = x_base, z_base
                    if (x + z) % 2 == 0:
                        x += 1
                    if not self.pane_parity_fn(x, z):
                        continue
                    for (dx, dz), face in face_of_delta.items():
                        if self.cactus_parity_fn(x + dx, z + dz):
                            ctx.set(
                                (x, y_cf_k, z),
                                BlockState("minecraft:wall_torch", facing=face),
                            )
                            break


__all__ = [
    "COBBLESTONE",
    "SAND",
    "CACTUS",
    "WATER",
    "COMPOSTER",
    "OAK_WALL_SIGN_WEST",
    "CONNECTABLE",
    "hopper",
    "chest",
    "glass_pane",
    "ParityFn",
    "CobbleCascadeFloor",
    "WaterSourceLine",
    "CactusPedestals",
    "GlassPaneCheckerboard",
    "HopperChainChannel",
    "HopperChainSplit",
    "ChannelSignRow",
    "PerimeterWalls",
    "PerimeterTorches",
    "InteriorTorches",
]
