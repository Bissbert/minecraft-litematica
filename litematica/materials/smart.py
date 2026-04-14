"""
Smart materials that use surface normals and neighbor context to select
orientation-aware blocks.

Three classes are provided:

- :class:`LayeredMaterial` — picks top / side / bottom blocks based on the
  Y component of the surface normal.
- :class:`SlopeAwareMaterial` — emits full blocks, stairs, or slabs depending
  on how steep the surface is.
- :class:`SeamComponent` — a pass-1 :class:`~litematica.core.component.Component`
  that rewrites corner and edge blocks in an already-placed layer.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import ClassVar, Set, Tuple

from ..core.component import BuildContext, Component
from ..core.material import Material
from ..core.types import BlockState, Vec3


# ---------------------------------------------------------------------------
# B.1  LayeredMaterial
# ---------------------------------------------------------------------------


@dataclass
class LayeredMaterial:
    """Picks ``top``, ``side``, or ``bottom`` based on the surface normal's Y.

    When the normal's Y component exceeds *threshold* the material delegates
    to *top*; when it is below *-threshold* it delegates to *bottom*;
    otherwise to *side*.  If *normal* is ``None`` the *side* material is
    always used.

    Args:
        top:       Material used when the surface faces upward.
        side:      Material used for vertical / near-vertical faces, and as
                   the default when no normal is available.
        bottom:    Material used when the surface faces downward.
        threshold: Y-component threshold above which a face counts as
                   top or bottom (default 0.7, i.e. ≈ 45° from horizontal).
    """

    material_name: ClassVar[str] = "layered"

    top: Material
    side: Material
    bottom: Material
    threshold: float = 0.7

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """Delegate to top, side, or bottom depending on *normal[1]*."""
        if normal is None or abs(normal[1]) < self.threshold:
            return self.side.select_block(position, normal, rng)
        if normal[1] > 0:
            return self.top.select_block(position, normal, rng)
        return self.bottom.select_block(position, normal, rng)


# ---------------------------------------------------------------------------
# B.2  SlopeAwareMaterial
# ---------------------------------------------------------------------------

# Mapping from dominant axis index to stair facing directions.
# Axis 0 = X, Axis 2 = Z.
# When the dominant horizontal component is positive we face *into* the
# slope; Minecraft stair facing is the direction the stair "opens" toward.
_AXIS_FACING: dict[Tuple[int, bool], str] = {
    (0, True): "east",
    (0, False): "west",
    (2, True): "south",
    (2, False): "north",
}


@dataclass
class SlopeAwareMaterial:
    """Emits full blocks, stairs, or slabs depending on the slope angle.

    Decision table based on the magnitude of ``normal[1]`` (the Y component
    of the outward surface normal):

    ===========================  =======================================
    ``|n_y|`` range              Block emitted
    ===========================  =======================================
    > 0.85                       Full block of *flat_block*
    0.5 < |n_y| <= 0.85          Stair (``stair_block_id``) with
                                 ``facing`` from the dominant horizontal
                                 axis; ``half="bottom"`` when facing up,
                                 ``half="top"`` when facing down.
    0.2 < |n_y| <= 0.5           Slab (``slab_block_id``) with
                                 ``type="bottom"`` when n_y > 0,
                                 ``type="top"`` when n_y < 0.
    else (<=0.2)                 Full block of *side_block*
    ===========================  =======================================

    When ``normal`` is ``None`` the material falls back to *side_block*.

    Args:
        flat_block:     Material for near-horizontal surfaces.
        side_block:     Material for near-vertical surfaces.
        slab_block_id:  String block ID for slab blocks
                        (e.g. ``"minecraft:cobblestone_slab"``).
        stair_block_id: String block ID for stair blocks
                        (e.g. ``"minecraft:cobblestone_stairs"``).
    """

    material_name: ClassVar[str] = "slope_aware"

    flat_block: Material
    side_block: Material
    slab_block_id: str
    stair_block_id: str

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """Return the block appropriate for this surface slope."""
        if normal is None:
            return self.side_block.select_block(position, normal, rng)

        ny = normal[1]
        abs_ny = abs(ny)

        if abs_ny > 0.85:
            return self.flat_block.select_block(position, normal, rng)

        if abs_ny > 0.5:
            # Stair: derive facing from the dominant horizontal axis.
            nx, _, nz = normal
            if abs(nx) >= abs(nz):
                axis, positive = 0, nx >= 0
            else:
                axis, positive = 2, nz >= 0
            facing = _AXIS_FACING[(axis, positive)]
            half = "bottom" if ny >= 0 else "top"
            return BlockState(self.stair_block_id, facing=facing, half=half)

        if abs_ny > 0.2:
            # Slab: type reflects which half the slab sits in.
            slab_type = "bottom" if ny > 0 else "top"
            return BlockState(self.slab_block_id, type=slab_type)

        # Nearly vertical — full side block.
        return self.side_block.select_block(position, normal, rng)


# ---------------------------------------------------------------------------
# B.3  SeamComponent
# ---------------------------------------------------------------------------


@dataclass
class SeamComponent(Component):
    """Pass-1 component that rewrites corner and edge blocks with trim blocks.

    In pass 0 this component does nothing.  In pass 1 it inspects every
    position whose block ID is in *target_blocks* and counts how many of its
    four cardinal horizontal neighbors (N/S/E/W) are also solid (i.e. present
    in ``ctx.blocks``).

    Rewrite rules:

    - Exactly **two** perpendicular solid neighbors → ``corner_id``
    - Exactly **one** solid neighbor → ``edge_id``
    - All other neighbor counts → leave unchanged

    "Perpendicular" is determined by checking that the two solid neighbors are
    not opposite each other (north+south or east+west).

    Args:
        target_blocks: Set of block IDs to consider for rewriting.
        corner_id:     Block ID to place at outer-corner positions.
        edge_id:       Block ID to place at single-edge positions.
    """

    target_blocks: Set[str]
    corner_id: str
    edge_id: str

    @property
    def passes(self) -> Tuple[int, ...]:
        return (0, 1)

    def build(self, ctx: BuildContext) -> None:
        if ctx.pass_index == 0:
            # Nothing to do on the structural pass.
            return

        # Horizontal cardinal directions only.
        horizontal = ("north", "south", "east", "west")
        opposite = {"north": "south", "south": "north", "east": "west", "west": "east"}

        for pos, block in list(ctx.blocks.items()):
            if block.id not in self.target_blocks:
                continue

            nb = ctx.neighbors(pos)
            solid_dirs = [d for d in horizontal if nb[d] is not None]
            count = len(solid_dirs)

            if count == 1:
                ctx.set(pos, self.edge_id)

            elif count == 2:
                d0, d1 = solid_dirs
                # Perpendicular means they are not opposites of each other.
                if opposite[d0] != d1:
                    ctx.set(pos, self.corner_id)
