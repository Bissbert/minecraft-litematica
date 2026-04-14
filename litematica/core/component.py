"""
Component model for building Scenes incrementally with multi-pass support.

A :class:`Component` contributes blocks to a :class:`BuildContext`. Components
declare which build passes they participate in (default: pass 0). The Scene
runs all components for pass 0 first, then pass 1, and so on. Within a pass,
components run in the order they were added to the scene.

Pass-index convention (documented):

- ``0`` — structural placement (cobble, water, hoppers, walls, signs, ...)
- ``1`` — connection-aware recomputation that depends on already-placed
  blocks (glass-pane connections, wall-torch facing, ...)
- ``2+`` — reserved for future use.

Concrete components in this module:

- :class:`ShapeComponent` wraps the existing shape + material + transform
  voxelization model into a Component. This is what :meth:`Scene.add` builds.
- :class:`FunctionComponent` wraps a plain ``Callable[[BuildContext], None]``
  for ad-hoc work (used heavily by farm builders).
- :class:`ImportedRegionComponent` wraps a pre-loaded block dictionary
  (from a .litematic file) for direct placement.
- :class:`StampComponent` lazily loads a .litematic file and stamps it
  into the scene with optional rotation/mirror/offset.
"""

from __future__ import annotations

import os
import random
import warnings
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, ClassVar, Dict, List, Tuple, Type

from .material import Material
from .shape import BaseShape
from .transform import Transform
from .types import AIR, BlockLike, BlockState, Vec3, Vec3Int, to_block_state


# ---------------------------------------------------------------------------
# Component registry (mirrors SHAPE_REGISTRY pattern)
# ---------------------------------------------------------------------------

# Maps registered_name -> Component subclass.
COMPONENT_REGISTRY: Dict[str, Type["Component"]] = {}

# Reverse map: Component class -> registered_name (populated by decorator).
_COMPONENT_REGISTRY_REVERSE: Dict[Type["Component"], str] = {}


def register_component(name: str):
    """Class decorator that registers a Component subclass under *name*.

    Raises ``ValueError`` on duplicate registration so workstream merges
    surface naming collisions immediately.

    Example::

        @register_component("stamp")
        @dataclass
        class StampComponent(Component):
            ...
    """
    def decorator(cls: Type["Component"]) -> Type["Component"]:
        if name in COMPONENT_REGISTRY:
            raise ValueError(
                f"Component name {name!r} is already registered to "
                f"{COMPONENT_REGISTRY[name].__name__}. Use a unique name."
            )
        COMPONENT_REGISTRY[name] = cls
        _COMPONENT_REGISTRY_REVERSE[cls] = name
        return cls
    return decorator


def get_component_registry_name(cls: Type["Component"]) -> str | None:
    """Return the registry name for a Component subclass, or None."""
    return _COMPONENT_REGISTRY_REVERSE.get(cls)


# ---------------------------------------------------------------------------
# BuildContext
# ---------------------------------------------------------------------------


@dataclass
class BuildContext:
    """Mutable shared state passed to every Component during a Scene build.

    All components in a Scene see and mutate the same ``blocks`` dictionary,
    so a pass-1 component can read what a pass-0 component placed earlier.
    Components within a pass also see each other's writes in the order they
    were added.

    The ``normals`` dictionary is populated by :class:`ShapeComponent` when
    ``pass_normals=True``.  Keys are the same ``Vec3Int`` block positions as
    ``blocks``; values are unit ``(nx, ny, nz)`` tuples pointing outward from
    the shape surface.
    """

    blocks: Dict[Vec3Int, BlockState] = field(default_factory=dict)
    normals: Dict[Vec3Int, Vec3] = field(default_factory=dict)
    rng: random.Random = field(default_factory=random.Random)
    pass_index: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    DIRECTIONS: ClassVar[Dict[str, Vec3Int]] = {
        "north": (0, 0, -1),
        "south": (0, 0, 1),
        "east": (1, 0, 0),
        "west": (-1, 0, 0),
        "up": (0, 1, 0),
        "down": (0, -1, 0),
    }

    # -- read --

    def get(self, pos: Vec3Int) -> BlockState | None:
        """Return the block at ``pos`` or ``None`` if empty."""
        return self.blocks.get(pos)

    def get_id(self, pos: Vec3Int) -> str:
        """Return the block ID at ``pos`` or ``minecraft:air`` if empty."""
        bs = self.blocks.get(pos)
        return bs.id if bs is not None else AIR.id

    def has(self, pos: Vec3Int) -> bool:
        """Return True if a block has been placed at ``pos``."""
        return pos in self.blocks

    def neighbors(self, pos: Vec3Int) -> Dict[str, BlockState | None]:
        """Return ``{direction_name: BlockState or None}`` for the six faces."""
        x, y, z = pos
        return {
            name: self.blocks.get((x + dx, y + dy, z + dz))
            for name, (dx, dy, dz) in self.DIRECTIONS.items()
        }

    def is_connectable(self, pos: Vec3Int, connectable_ids: set) -> Dict[str, bool]:
        """For each cardinal direction, report whether the neighbor's id is
        in ``connectable_ids`` (used by glass panes, fences, walls, etc.)."""
        x, y, z = pos
        result: Dict[str, bool] = {}
        for name in ("north", "south", "east", "west"):
            dx, dy, dz = self.DIRECTIONS[name]
            nb = self.blocks.get((x + dx, y + dy, z + dz))
            result[name] = nb is not None and nb.id in connectable_ids
        return result

    # -- write --

    def set(self, pos: Vec3Int, block: BlockLike) -> None:
        """Place a block at ``pos``. Later writes overwrite earlier ones."""
        self.blocks[pos] = to_block_state(block)


# ---------------------------------------------------------------------------
# Component base
# ---------------------------------------------------------------------------


class Component(ABC):
    """Abstract base for anything that contributes blocks to a Scene.

    Subclasses must implement :meth:`build` and may override the ``passes``
    class attribute to opt in to multiple passes.
    """

    @property
    def passes(self) -> Tuple[int, ...]:
        """Pass indices in which this component runs (default: pass 0 only)."""
        return (0,)

    @abstractmethod
    def build(self, ctx: BuildContext) -> None:
        """Contribute blocks to ``ctx``."""
        raise NotImplementedError


# ---------------------------------------------------------------------------
# ShapeComponent — wraps the existing shape + material model
# ---------------------------------------------------------------------------


@dataclass
class ShapeComponent(Component):
    """A geometric shape placed in the scene with a material and transform.

    This is the component equivalent of the legacy ``SceneElement``.
    :meth:`Scene.add` builds one of these. ``shell_thickness=0`` means a
    solid shape; positive values produce a hollow shell.

    When ``pass_normals=True``, the component also computes
    ``surface_normal_batch`` for every surviving voxel position and stores
    the unit normals in ``ctx.normals``.  This is consumed by smart materials
    in Workstream B.
    """

    shape: BaseShape
    material: Material
    transform: Transform = field(default_factory=Transform.identity)
    shell_thickness: float = 0.0
    name: str = ""
    pass_normals: bool = False
    _passes: Tuple[int, ...] = (0,)

    @property
    def passes(self) -> Tuple[int, ...]:
        return self._passes

    def build(self, ctx: BuildContext) -> None:
        import numpy as np

        # Lazy import to break the core ↔ operations cycle.
        from ..operations.csg import TransformedShape

        if self.transform.is_identity():
            effective: BaseShape = self.shape
        else:
            effective = TransformedShape(self.shape, self.transform)

        positions = list(effective.voxelize(self.shell_thickness))

        # Optionally compute and store surface normals
        if self.pass_normals and positions:
            pts = np.array(positions, dtype=np.float64)
            normals_arr = effective.surface_normal_batch(pts)
            for i, pos in enumerate(positions):
                n = normals_arr[i]
                ctx.normals[pos] = (float(n[0]), float(n[1]), float(n[2]))

        for pos in positions:
            block = self.material.select_block(
                position=(float(pos[0]), float(pos[1]), float(pos[2])),
                rng=ctx.rng,
            )
            ctx.set(pos, block)


# ---------------------------------------------------------------------------
# FunctionComponent — wrap a plain callable
# ---------------------------------------------------------------------------


@dataclass
class FunctionComponent(Component):
    """Wrap a ``Callable[[BuildContext], None]`` as a component.

    Useful for one-off builders like farm helpers that don't need a full
    subclass. Use the ``passes`` constructor argument to opt in to
    multi-pass execution.
    """

    fn: Callable[[BuildContext], None]
    name: str = ""
    _passes: Tuple[int, ...] = (0,)

    def __init__(
        self,
        fn: Callable[[BuildContext], None],
        passes: Tuple[int, ...] = (0,),
        name: str = "",
    ) -> None:
        self.fn = fn
        self._passes = tuple(passes)
        self.name = name

    @property
    def passes(self) -> Tuple[int, ...]:
        return self._passes

    def build(self, ctx: BuildContext) -> None:
        self.fn(ctx)


# ---------------------------------------------------------------------------
# ImportedRegionComponent — wraps a pre-loaded block dictionary
# ---------------------------------------------------------------------------

@register_component("imported_region")
@dataclass
class ImportedRegionComponent(Component):
    """A block dictionary loaded from a .litematic region, placed as-is.

    ``blocks`` maps ``Vec3Int`` positions (in the region's own coordinate
    system, starting at 0) to ``BlockState`` instances.  ``offset`` is
    added to every position before writing into the ``BuildContext``.

    Air blocks are skipped — they would overwrite previously placed blocks.
    """

    blocks: Dict[Vec3Int, BlockState] = field(default_factory=dict)
    offset: Vec3Int = (0, 0, 0)
    _passes: Tuple[int, ...] = (0,)

    @property
    def passes(self) -> Tuple[int, ...]:
        return self._passes

    def build(self, ctx: BuildContext) -> None:
        ox, oy, oz = self.offset
        for (x, y, z), bs in self.blocks.items():
            if bs.id == AIR.id:
                continue
            ctx.set((x + ox, y + oy, z + oz), bs)


# ---------------------------------------------------------------------------
# Block rotation helpers for StampComponent
# ---------------------------------------------------------------------------

# Clockwise 90-degree Y-rotation for facing values.
# N -> E -> S -> W -> N  (one application = 90° CW when viewed from above)
_FACING_ROTATE_CW: Dict[str, str] = {
    "north": "east",
    "east": "south",
    "south": "west",
    "west": "north",
}

# Block IDs (or substrings) whose `facing` property should be rotated.
# Map: block_id_substring -> list of property names that are directional.
# For substring matching we check if the key appears in the block id.
BLOCK_ROTATION_TABLE: Dict[str, Dict[str, Dict[str, str]]] = {
    # Hopper: facing is the output direction
    "minecraft:hopper": {
        "facing": _FACING_ROTATE_CW,
    },
    # Chests
    "minecraft:chest": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:trapped_chest": {
        "facing": _FACING_ROTATE_CW,
    },
    # Furnace family
    "minecraft:furnace": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:smoker": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:blast_furnace": {
        "facing": _FACING_ROTATE_CW,
    },
    # Dispenser / dropper
    "minecraft:dispenser": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:dropper": {
        "facing": _FACING_ROTATE_CW,
    },
    # Observer
    "minecraft:observer": {
        "facing": _FACING_ROTATE_CW,
    },
    # Repeater / comparator (facing = input side)
    "minecraft:repeater": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:comparator": {
        "facing": _FACING_ROTATE_CW,
    },
    # Piston / sticky piston
    "minecraft:piston": {
        "facing": _FACING_ROTATE_CW,
    },
    "minecraft:sticky_piston": {
        "facing": _FACING_ROTATE_CW,
    },
    # Doors (facing = hinge direction)
    "minecraft:oak_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:spruce_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:birch_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:jungle_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:acacia_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:dark_oak_door": {"facing": _FACING_ROTATE_CW},
    "minecraft:iron_door": {"facing": _FACING_ROTATE_CW},
    # Trapdoors
    "minecraft:oak_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:spruce_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:birch_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:jungle_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:acacia_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:dark_oak_trapdoor": {"facing": _FACING_ROTATE_CW},
    "minecraft:iron_trapdoor": {"facing": _FACING_ROTATE_CW},
}

# Substring patterns for stair variants (all end in _stairs)
_STAIRS_SUBSTRING = "_stairs"
# Sign variants (wall and standing)
_WALL_SIGN_SUBSTRING = "_wall_sign"

# Cache of unknown block IDs that produced a rotation warning so we only
# warn once per block id per process run.
_ROTATION_WARNED: set = set()


def _rotate_block_state(bs: BlockState, times: int) -> BlockState:
    """Return a new BlockState with directional properties rotated CW by
    ``times * 90`` degrees around the Y axis.

    Stairs use both `facing` and leave `shape` intact (in-game updates it).
    Wall signs use `facing`. Standing signs use `rotation` (0-15) and are
    rotated by adding ``4 * times`` mod 16.
    Unknown directional blocks: rotate position only and warn once.
    """
    if times == 0:
        return bs

    props = dict(bs.properties)

    # --- Stairs (substring match) ---
    if _STAIRS_SUBSTRING in bs.id:
        if "facing" in props:
            f = props["facing"]
            for _ in range(times):
                f = _FACING_ROTATE_CW.get(f, f)
            props["facing"] = f
        return BlockState(bs.id, **props)

    # --- Wall signs ---
    if _WALL_SIGN_SUBSTRING in bs.id:
        if "facing" in props:
            f = props["facing"]
            for _ in range(times):
                f = _FACING_ROTATE_CW.get(f, f)
            props["facing"] = f
        return BlockState(bs.id, **props)

    # --- Standing signs (rotation 0-15) ---
    if bs.id.endswith("_sign") and not _WALL_SIGN_SUBSTRING in bs.id:
        if "rotation" in props:
            try:
                rot = (int(props["rotation"]) + 4 * times) % 16
                props["rotation"] = str(rot)
            except ValueError:
                pass
        return BlockState(bs.id, **props)

    # --- Exact-match table ---
    if bs.id in BLOCK_ROTATION_TABLE:
        entry = BLOCK_ROTATION_TABLE[bs.id]
        for prop_name, rotate_map in entry.items():
            if prop_name in props:
                val = props[prop_name]
                for _ in range(times):
                    val = rotate_map.get(val, val)
                props[prop_name] = val
        return BlockState(bs.id, **props)

    # --- Unknown block with `facing` property: warn once and rotate anyway ---
    if "facing" in props:
        if bs.id not in _ROTATION_WARNED:
            _ROTATION_WARNED.add(bs.id)
            warnings.warn(
                f"StampComponent: block {bs.id!r} has a `facing` property but "
                f"is not in BLOCK_ROTATION_TABLE. Rotating position only — "
                f"add it to BLOCK_ROTATION_TABLE for accurate results.",
                stacklevel=3,
            )

    # No rotation for unrecognised blocks
    return bs


def _rotate_position(x: int, y: int, z: int, times: int) -> Vec3Int:
    """Rotate (x, y, z) CW around the Y-axis *times* × 90°.

    CW rotation by 90° (viewed from above, +Y up):
        (x, y, z) → (z, y, -x)
    """
    for _ in range(times % 4):
        x, z = z, -x
    return (x, y, z)


def _mirror_position(x: int, y: int, z: int) -> Vec3Int:
    """Mirror across the XY plane (flip Z)."""
    return (x, y, -z)


def _mirror_block_state(bs: BlockState) -> BlockState:
    """Mirror a block state's facing across the XY plane (flip north/south)."""
    props = dict(bs.properties)
    if "facing" in props:
        flip = {"north": "south", "south": "north"}
        props["facing"] = flip.get(props["facing"], props["facing"])
    return BlockState(bs.id, **props)


# Module-level stamp cache: (path, mtime) -> Dict[Vec3Int, BlockState]
_STAMP_CACHE: Dict[Tuple[str, float], Dict[Vec3Int, BlockState]] = {}


def _load_stamp_blocks(path: str) -> Dict[Vec3Int, BlockState]:
    """Load all non-air blocks from a .litematic file, with mtime-based cache.

    Blocks from all regions are merged into a single coordinate space using
    each region's schematic offsets (min_schem_x/y/z).
    """
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = 0.0
    cache_key = (path, mtime)
    if cache_key in _STAMP_CACHE:
        return _STAMP_CACHE[cache_key]

    # Lazy import to avoid circular dependency at module load time.
    from litematica.import_.litematic import _load_blocks_from_schematic
    blocks = _load_blocks_from_schematic(path)
    _STAMP_CACHE[cache_key] = blocks
    return blocks


# ---------------------------------------------------------------------------
# StampComponent — paste a .litematic file into the scene
# ---------------------------------------------------------------------------

@register_component("stamp")
@dataclass
class StampComponent(Component):
    """Place a saved .litematic file into the scene.

    The file is loaded lazily on the first ``build()`` call and cached in
    ``_STAMP_CACHE`` keyed by ``(path, mtime)`` so repeated stamps of the
    same file do not re-parse the NBT.

    Parameters
    ----------
    path:
        Absolute or relative path to the ``.litematic`` file.
    offset:
        Translation applied after rotation/mirror, in world coordinates.
    rotation:
        Clockwise Y-axis rotation in degrees: 0, 90, 180, or 270.
    mirror:
        If ``True``, mirror the stamp across the XZ plane (flip Z) before
        applying rotation.
    """

    path: str
    offset: Vec3Int = (0, 0, 0)
    rotation: int = 0
    mirror: bool = False
    _passes: Tuple[int, ...] = (0,)

    @property
    def passes(self) -> Tuple[int, ...]:
        return self._passes

    def build(self, ctx: BuildContext) -> None:
        blocks = _load_stamp_blocks(self.path)
        times = (self.rotation // 90) % 4
        ox, oy, oz = self.offset

        for (x, y, z), bs in blocks.items():
            if bs.id == AIR.id:
                continue
            px, py, pz = x, y, z
            if self.mirror:
                px, py, pz = _mirror_position(px, py, pz)
                bs = _mirror_block_state(bs)
            if times:
                px, py, pz = _rotate_position(px, py, pz, times)
                bs = _rotate_block_state(bs, times)
            ctx.set((px + ox, py + oy, pz + oz), bs)


__all__ = [
    "BuildContext",
    "Component",
    "ShapeComponent",
    "FunctionComponent",
    "ImportedRegionComponent",
    "StampComponent",
    "COMPONENT_REGISTRY",
    "register_component",
    "get_component_registry_name",
    "BLOCK_ROTATION_TABLE",
]
