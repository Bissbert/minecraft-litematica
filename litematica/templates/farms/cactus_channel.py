#!/usr/bin/env python3
"""Cactus bonemeal farm — composed entirely of framework components.

The :class:`CactusFarm` orchestrator computes the tier math (Y values,
parity, layer offsets) and assembles a :class:`Scene` from components in
:mod:`.cactus_components`. The actual block placement happens inside the
components via the multi-pass :class:`BuildContext`, so this module no
longer touches ``litemapy`` directly.

Two modes:
  --mode channel  Single hopper chain along the east wall, all items flow
                  south to the SE corner (1 composter + 1 chest).
  --mode split    Hopper chain split at the middle z, north half flows
                  south, south half flows north, meeting at center
                  (2 composters + double chest).
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Set

from ...scene.scene import Scene
from ..base import TemplateBuilder
from .layout import LayerStack
from .cactus_components import (
    CactusPedestals,
    ChannelSignRow,
    CobbleCascadeFloor,
    GlassPaneCheckerboard,
    HopperChainChannel,
    HopperChainSplit,
    InteriorTorches,
    PerimeterTorches,
    PerimeterWalls,
    WaterSourceLine,
)


# Resolve the project's output/ directory regardless of where this module
# is imported from. ``__file__`` is litematica/templates/farms/cactus_channel.py
# so the project root is three levels up.
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT_DIR = _PROJECT_ROOT / "output"


TIER_SIZE = 7
BASE_WATER_Y = 5         # water Y of the east-most (lowest) tier on layer 0
TORCH_STEP = 7           # spacing of perimeter torches along each wall
INTERIOR_TORCH_STEP = 6  # spacing of interior pedestal torches


class CactusFarm(TemplateBuilder):
    """Parametric cactus-bonemeal farm builder.

    Y layout (layer 0):

    - ``Y=0..1``: empty space below the chest
    - ``Y=2``: chest + output hopper
    - ``Y=3``: composter
    - ``Y=4``: hopper chain (below water) + tier-6 struct
    - ``Y=5..(5+max_offset)``: water cascade tiers
    - ``Y=y_cf``: cobblestone pedestals
    - ``Y=y_cf+1``: sand
    - ``Y=y_cf+2``: cactus
    - ``Y=y_pane``: glass panes between pedestals

    Cactus-only layers (``layers > 1``) stack on top, each occupying
    ``stride = max_offset + 6`` Y levels.
    """

    def __init__(
        self,
        mode: str,
        width: int,
        depth: int,
        layers: int,
        output_name: str,
    ) -> None:
        if mode not in ("channel", "split"):
            raise ValueError(f"mode must be 'channel' or 'split', got {mode!r}")
        if width < 5:
            raise ValueError(f"width must be >= 5, got {width}")
        if depth < 5:
            raise ValueError(f"depth must be >= 5, got {depth}")
        if layers < 1:
            raise ValueError(f"layers must be >= 1, got {layers}")

        self.mode = mode
        self.width = width
        self.depth = depth
        self.layers = layers
        self.output_name = output_name

        self.n_tiers = (width + TIER_SIZE - 1) // TIER_SIZE
        self.max_offset = self.n_tiers - 1

        # x layout: 0 wall | 1..width interior | width+1 hopper col | width+2 east wall/chest
        self.total_x = width + 3
        self.total_z = depth + 2

        # Original Y arithmetic (kept as the canonical source of truth).
        self._stride = self.max_offset + 6
        self._y_cf_0 = BASE_WATER_Y + self.max_offset + 1
        self._y_pane_0 = self._y_cf_0 + 3
        self.total_y = self._y_pane_0 + 1 + (self.layers - 1) * self._stride

        # Declarative layout — built from the same arithmetic so both APIs
        # always agree.  Internal code can query either representation.
        self._layout = self._build_layout()

    def _build_layout(self) -> LayerStack:
        """Construct a :class:`LayerStack` that mirrors the Y arithmetic exactly.

        The farm's Y structure per cactus layer is::

            Y = (BASE_WATER_Y - 1) + i*stride   tier-6 structural block
            Y = BASE_WATER_Y       + i*stride   lowest water tile
            ...                                  water cascade (max_offset rows)
            Y = _y_cf_0            + i*stride   cobble pedestals (row 0)
            Y = _y_cf_0+1          + i*stride   sand (row 1)
            Y = _y_cf_0+2          + i*stride   cactus (row 2)
            Y = _y_pane_0          + i*stride   glass panes

        The collection subsystem (chest/hopper/composter) lives at fixed Y
        positions below the first tier regardless of layer count.

        Named layers exposed here:

        - ``"t6_struct"``  — tier-6 structural row, count=layers, stride=stride
        - ``"water_cascade"`` — water source row (lowest water level), count=layers
        - ``"pedestals"``  — cactus-pedestal group (height=3), count=layers
        - ``"panes"``      — glass-pane row, count=layers
        - ``"hopper_chain"`` — hopper column row at Y=BASE_WATER_Y-1 (layer 0)
        - ``"collection"`` — chest/composter rows at Y=0..BASE_WATER_Y-2
        """
        from .layout import Layer

        stack = LayerStack(base_y=0)

        # Collection sub-system: fixed below the hopper chain regardless of
        # farm size.  Occupies Y=0 .. BASE_WATER_Y-2.
        collection_height = BASE_WATER_Y - 1   # = 4 rows (Y 0-3)
        stack.add("collection", height=collection_height)

        # Hopper chain row at Y = BASE_WATER_Y - 1 = 4 (= t6_struct layer 0).
        # This is also the tier-6 structural Y for layer 0.
        stack.add("hopper_chain", height=1)

        # From here the layout is parametric per cactus layer.  We cannot use
        # contiguous stack.add() because the cascade + pedestal section expands
        # with max_offset — so we attach the remaining layers with explicit
        # min_y values derived from the original arithmetic.

        t6_y0 = BASE_WATER_Y - 1   # = 4

        # Tier-6 structural rows: one per cactus layer.
        stack.layers["t6_struct"] = Layer(
            name="t6_struct",
            height=1,
            count=self.layers,
            stride=self._stride,
            min_y=t6_y0,
        )

        # Water cascade: one row per cactus layer (the lowest water tile).
        stack.layers["water_cascade"] = Layer(
            name="water_cascade",
            height=1,
            count=self.layers,
            stride=self._stride,
            min_y=BASE_WATER_Y,
        )

        # Pedestal group: cobble (row 0) + sand (row 1) + cactus (row 2).
        stack.layers["pedestals"] = Layer(
            name="pedestals",
            height=3,
            count=self.layers,
            stride=self._stride,
            min_y=self._y_cf_0,
        )

        # Glass-pane row.
        stack.layers["panes"] = Layer(
            name="panes",
            height=1,
            count=self.layers,
            stride=self._stride,
            min_y=self._y_pane_0,
        )

        # Advance the cursor so top_y is correct.
        stack._cursor = self.total_y

        return stack

    # -- parity / tier helpers --

    def _is_main_interior(self, x: int, z: int) -> bool:
        return 2 <= x <= self.width - 1 and 2 <= z <= self.depth - 1

    def _is_cactus_pos(self, x: int, z: int) -> bool:
        return self._is_main_interior(x, z) and (x + z) % 2 == 0

    def _is_pane_pos(self, x: int, z: int) -> bool:
        return self._is_main_interior(x, z) and (x + z) % 2 == 1

    def _t6_struct_y_for_layer(self, layer_index: int) -> int:
        return (BASE_WATER_Y - 1) + layer_index * self._stride

    def _chest_zs(self) -> Set[int]:
        if self.mode == "channel":
            return {self.depth}
        mid_n = self.depth // 2
        return {mid_n, mid_n + 1}

    # -- build --

    def build(self) -> Scene:
        """Compose the farm as a :class:`Scene` of components."""
        scene = Scene(
            name=self.output_name,
            author="CactusFarm",
            description=f"Stepped east-cascade cactus farm ({self.mode} mode)",
        )

        # Per-layer components: cascade floor, source line, pedestals, panes.
        for layer_index in range(self.layers):
            t6_struct = self._t6_struct_y_for_layer(layer_index)
            y_cf = t6_struct + self.max_offset + 2
            y_pane = y_cf + 3
            tier0_water_y = t6_struct + self.max_offset + 1

            scene.add_component(
                CobbleCascadeFloor(
                    width=self.width,
                    depth=self.depth,
                    t6_struct_y=t6_struct,
                    max_offset=self.max_offset,
                    tier_size=TIER_SIZE,
                )
            )
            scene.add_component(
                WaterSourceLine(
                    x=1,
                    y=tier0_water_y,
                    z_min=1,
                    z_max=self.depth,
                )
            )
            scene.add_component(
                CactusPedestals(
                    width=self.width,
                    depth=self.depth,
                    y_cf=y_cf,
                    parity_fn=self._is_cactus_pos,
                )
            )
            scene.add_component(
                GlassPaneCheckerboard(
                    width=self.width,
                    depth=self.depth,
                    y_pane=y_pane,
                    parity_fn=self._is_pane_pos,
                )
            )

        # Layer-0 collection (hoppers + composter + chest).
        col = self.width + 1
        water_y_base = self._t6_struct_y_for_layer(0) + 1  # = BASE_WATER_Y
        hy = water_y_base - 1
        cy = water_y_base - 2
        oy = water_y_base - 3
        if self.mode == "channel":
            scene.add_component(
                HopperChainChannel(col=col, hy=hy, cy=cy, oy=oy, depth=self.depth)
            )
        else:
            scene.add_component(
                HopperChainSplit(col=col, hy=hy, cy=cy, oy=oy, depth=self.depth)
            )

        # Channel signs cap each upper layer's waterfall in the hopper column.
        if self.layers > 1:
            for k in range(self.layers):
                t6_struct_k = self._t6_struct_y_for_layer(k)
                t6_water_k = t6_struct_k + 1
                scene.add_component(
                    ChannelSignRow(col=col, y_water=t6_water_k, depth=self.depth)
                )

        # Single perimeter wall component spanning all layers.
        scene.add_component(
            PerimeterWalls(
                width=self.width,
                depth=self.depth,
                total_x=self.total_x,
                total_z=self.total_z,
                layers=self.layers,
                max_offset=self.max_offset,
                tier_size=TIER_SIZE,
                base_water_y=BASE_WATER_Y,
                stride=self._stride,
                chest_zs=self._chest_zs(),
                chest_y=oy,
            )
        )

        # Torches — placed after walls so they sit against valid attachment.
        scene.add_component(
            PerimeterTorches(
                width=self.width,
                depth=self.depth,
                layers=self.layers,
                max_offset=self.max_offset,
                base_water_y=BASE_WATER_Y,
                stride=self._stride,
                torch_step=TORCH_STEP,
            )
        )
        scene.add_component(
            InteriorTorches(
                width=self.width,
                depth=self.depth,
                layers=self.layers,
                max_offset=self.max_offset,
                base_water_y=BASE_WATER_Y,
                stride=self._stride,
                torch_step=INTERIOR_TORCH_STEP,
                cactus_parity_fn=self._is_cactus_pos,
                pane_parity_fn=self._is_pane_pos,
            )
        )

        return scene

    # -- save / stats --

    def save(self, output_dir: Path | str | None = None) -> Path:
        """Build the scene and write a ``.litematic`` file."""
        scene = self.build()
        out_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{self.output_name}.litematic"
        scene.save_litematic(str(path))
        return path

    def print_stats(self) -> None:
        per_layer = sum(
            1
            for x in range(1, self.width + 1)
            for z in range(1, self.depth + 1)
            if self._is_cactus_pos(x, z)
        )
        total = per_layer * self.layers
        cactus_hr = total * 2.2
        bonemeal_hr = cactus_hr / 14
        print(f"\n=== Cactus Farm ({self.mode}) ===")
        print(f"Dimensions:           {self.total_x}W x {self.total_y}H x {self.total_z}L")
        print(f"Cactus layers:        {self.layers} (cactus-only stride {self._stride})")
        print(f"Tiers (east-stepped): {self.n_tiers}")
        print(f"Cactus per layer:     {per_layer}")
        print(f"Total cactus:         {total}")
        print(f"Cactus/hr:            ~{cactus_hr:.0f}")
        print(f"Bonemeal/hr:          ~{bonemeal_hr:.1f}")
        if self.mode == "split":
            print(
                f"Collection points:    2 composters per layer → "
                f"double chest at z=[{self.depth // 2},{self.depth // 2 + 1}]"
            )
        else:
            print("Collection points:    1 composter per layer → chest at SE corner")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Cactus bonemeal farm (channel or split)")
    parser.add_argument("--mode", choices=["channel", "split"], default="channel")
    parser.add_argument("--width", type=int, default=45)
    parser.add_argument("--depth", type=int, default=45)
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Base filename (no extension). Defaults to "
             "'cactus_farm_<mode>_<W>x<D>[_<N>L]'.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help=f"Directory for the .litematic file. Default: {DEFAULT_OUTPUT_DIR}",
    )
    args = parser.parse_args(argv)

    suffix = f"_{args.layers}L" if args.layers > 1 else ""
    output = args.output or f"cactus_farm_{args.mode}_{args.width}x{args.depth}{suffix}"
    farm = CactusFarm(args.mode, args.width, args.depth, args.layers, output)
    path = farm.save(args.output_dir)
    print(f"Saved: {path}")
    farm.print_stats()


if __name__ == "__main__":
    main()
