# `litematica/core/component.py` — Component Model

> **Diataxis type:** Reference

## Overview

`component.py` defines the **multi-pass build model** that orchestrates how shapes, materials, and ad-hoc block-placement logic combine into a final block dictionary for export. It is the most central module in the core layer: every Minecraft block that ends up in a `.litematic` file was placed here.

The fundamental design is a **two-level composition**:

1. A `BuildContext` is a mutable dictionary of `Vec3Int → BlockState` mappings (plus surface normals and shared metadata). It is the accumulator that all components write into.
2. A `Component` is any object that accepts a `BuildContext` and writes blocks into it. Components declare which **pass indices** they participate in. The Scene runner executes all pass-0 components first (in insertion order), then all pass-1 components, etc.

This pass-indexed execution model solves a fundamental ordering problem in Minecraft: connection-aware blocks (glass panes, fences, walls, signs) need to inspect already-placed neighbours before deciding which block-state properties to set. A pass-0 component places the structural geometry; a pass-1 component reads what was placed and rewrites connection-sensitive blocks with correct facing/shape properties.

Four concrete component types are provided:

- `ShapeComponent` — geometric shape + material + transform, the component produced by `Scene.add`
- `FunctionComponent` — wraps any `Callable[[BuildContext], None]` for ad-hoc logic
- `ImportedRegionComponent` — places a pre-loaded block dictionary at an offset
- `StampComponent` — lazily loads a `.litematic` file and pastes it with optional Y-axis rotation and Z-mirror

Source file: `litematica/core/component.py`

---

## Module Architecture Diagram

```mermaid
classDiagram
    class BuildContext {
        +blocks: Dict~Vec3Int, BlockState~
        +normals: Dict~Vec3Int, Vec3~
        +rng: random.Random
        +pass_index: int
        +metadata: Dict~str, Any~
        +DIRECTIONS: ClassVar[Dict]
        +get(pos) BlockState|None
        +get_id(pos) str
        +has(pos) bool
        +set(pos, block) None
        +neighbors(pos) Dict~str, BlockState|None~
        +is_connectable(pos, connectable_ids) Dict~str, bool~
    }

    class Component {
        <<abstract>>
        +passes: Tuple~int~ = (0,)
        +build(ctx: BuildContext) None*
    }

    class ShapeComponent {
        +shape: BaseShape
        +material: Material
        +transform: Transform
        +shell_thickness: float
        +name: str
        +pass_normals: bool
        +build(ctx) None
    }

    class FunctionComponent {
        +fn: Callable
        +name: str
        +build(ctx) None
    }

    class ImportedRegionComponent {
        +blocks: Dict~Vec3Int, BlockState~
        +offset: Vec3Int
        +build(ctx) None
    }

    class StampComponent {
        +path: str
        +offset: Vec3Int
        +rotation: int
        +mirror: bool
        +build(ctx) None
    }

    Component <|-- ShapeComponent
    Component <|-- FunctionComponent
    Component <|-- ImportedRegionComponent
    Component <|-- StampComponent
    ShapeComponent --> BuildContext : writes to
    FunctionComponent --> BuildContext : writes to
    ImportedRegionComponent --> BuildContext : writes to
    StampComponent --> BuildContext : writes to
```

Evidence: `litematica/core/component.py:88–585`

---

## Multi-Pass Execution — Sequence Diagram

```mermaid
sequenceDiagram
    participant Scene
    participant CTX as BuildContext
    participant P0A as Pass-0 Component A
    participant P0B as Pass-0 Component B
    participant P1A as Pass-1 Component A

    Scene->>CTX: create BuildContext(rng=seeded)
    Scene->>CTX: pass_index = 0
    Scene->>P0A: build(ctx)
    P0A->>CTX: set(pos, block) × N
    Scene->>P0B: build(ctx)
    P0B->>CTX: set(pos, block) × M
    Note over CTX: All pass-0 blocks visible
    Scene->>CTX: pass_index = 1
    Scene->>P1A: build(ctx)
    P1A->>CTX: get(pos), neighbors(pos)
    P1A->>CTX: set(pos, updated_block)
    Scene-->>Scene: return ctx.blocks
```

_Pass-1 components can read every block placed in pass 0, enabling connection-aware block-state rewriting._

Evidence: `litematica/core/component.py:8–25`

---

## Component Registry

**Source:** `litematica/core/component.py:44–81`

Two module-level dictionaries and two functions form the registry:

```python
COMPONENT_REGISTRY: Dict[str, Type[Component]]
_COMPONENT_REGISTRY_REVERSE: Dict[Type[Component], str]
```

### `register_component(name: str)` — class decorator

```python
def register_component(name: str): ...
```

Registers a `Component` subclass under `name`. Raises `ValueError` on duplicate registration so naming collisions surface immediately rather than silently replacing an entry. (`litematica/core/component.py:54–76`)

```python
from litematica.core.component import register_component, Component, BuildContext
from dataclasses import dataclass

@register_component("my_placer")
@dataclass
class MyPlacer(Component):
    def build(self, ctx: BuildContext) -> None:
        ctx.set((0, 64, 0), "minecraft:diamond_block")
```

### `get_component_registry_name(cls) -> str | None`

Returns the registered name for a class, or `None` if not registered. Used during YAML serialization to write component type tags. (`litematica/core/component.py:79–81`)

Pre-registered entries (via `@register_component`):

| Registry key | Class |
|---|---|
| `"imported_region"` | `ImportedRegionComponent` |
| `"stamp"` | `StampComponent` |

---

## Class: `BuildContext`

**Source:** `litematica/core/component.py:89–157`

The mutable shared accumulator passed to every `Component.build` call. All components within a pass (and across passes) share the same instance, so later writes overwrite earlier ones — placement order is the tiebreaker for overlapping shapes.

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `blocks` | `Dict[Vec3Int, BlockState]` | `{}` | The block dictionary being built |
| `normals` | `Dict[Vec3Int, Vec3]` | `{}` | Surface normals, populated by `ShapeComponent(pass_normals=True)` |
| `rng` | `random.Random` | `random.Random()` | RNG for material selection; seed before use for reproducibility |
| `pass_index` | `int` | `0` | Current pass being executed; updated by the Scene runner |
| `metadata` | `Dict[str, Any]` | `{}` | Arbitrary shared state for cross-component communication |

### Class variable: `DIRECTIONS`

```python
DIRECTIONS: ClassVar[Dict[str, Vec3Int]] = {
    "north": (0, 0, -1),
    "south": (0, 0,  1),
    "east":  (1, 0,  0),
    "west":  (-1, 0, 0),
    "up":    (0, 1,  0),
    "down":  (0, -1, 0),
}
```

Standard Minecraft cardinal directions as integer offsets. (`litematica/core/component.py:110–117`)

### Read methods

#### `get(pos: Vec3Int) -> BlockState | None`

Returns the block at `pos`, or `None` if no block has been placed there. (`litematica/core/component.py:121–123`)

#### `get_id(pos: Vec3Int) -> str`

Returns the block ID at `pos`, or `"minecraft:air"` if the position is empty. Avoids `None`-checks in common patterns. (`litematica/core/component.py:125–128`)

#### `has(pos: Vec3Int) -> bool`

Returns `True` if a block has been placed at `pos`. (`litematica/core/component.py:130–132`)

#### `neighbors(pos: Vec3Int) -> Dict[str, BlockState | None]`

Returns a dict mapping each of the six face direction names to the `BlockState` at that neighbour, or `None` if the neighbour is empty.

```python
# In a pass-1 component
def build(self, ctx: BuildContext) -> None:
    for pos in list(ctx.blocks.keys()):
        if ctx.get_id(pos) == "minecraft:oak_fence":
            nb = ctx.neighbors(pos)
            connects = {d: nb[d] is not None for d in ("north","south","east","west")}
            # rewrite block state with correct connections
```

(`litematica/core/component.py:134–139`)

#### `is_connectable(pos: Vec3Int, connectable_ids: set) -> Dict[str, bool]`

For each horizontal direction, reports whether the neighbour's block ID is in `connectable_ids`. Designed for glass panes, fences, and walls. (`litematica/core/component.py:141–151`)

```python
FENCE_IDS = {"minecraft:oak_fence", "minecraft:oak_fence_gate"}
result = ctx.is_connectable((x, y, z), FENCE_IDS)
# {"north": True, "south": False, "east": True, "west": False}
```

### Write method

#### `set(pos: Vec3Int, block: BlockLike) -> None`

Places a block. Accepts either a string block ID or a `BlockState`. Later calls overwrite earlier ones at the same position. Internally calls `to_block_state(block)`. (`litematica/core/component.py:155–157`)

---

## Abstract class: `Component`

**Source:** `litematica/core/component.py:165–180`

```python
class Component(ABC):
    @property
    def passes(self) -> Tuple[int, ...]:
        return (0,)

    @abstractmethod
    def build(self, ctx: BuildContext) -> None: ...
```

Subclasses may override `passes` to return multiple indices. A component that returns `(0, 1)` will have its `build` method called twice — once in pass 0 and once in pass 1. The component must inspect `ctx.pass_index` to differentiate behaviour between passes.

---

## Class: `ShapeComponent`

**Source:** `litematica/core/component.py:188–240`

The primary geometric component. This is the object created internally by `Scene.add(shape, material, transform, shell_thickness)`.

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `shape` | `BaseShape` | required | The SDF shape to voxelize |
| `material` | `Material` | required | Block selection policy |
| `transform` | `Transform` | `Transform.identity()` | World-space placement transform |
| `shell_thickness` | `float` | `0.0` | `0` = solid; `> 0` = hollow shell |
| `name` | `str` | `""` | Descriptive name for debugging |
| `pass_normals` | `bool` | `False` | If `True`, compute and store surface normals in `ctx.normals` |
| `_passes` | `Tuple[int, ...]` | `(0,)` | Pass indices (via `passes` property) |

### `build(ctx: BuildContext) -> None`

**Source:** `litematica/core/component.py:214–240`

The build algorithm:

1. If `transform.is_identity()`, uses the shape directly; otherwise wraps it in `TransformedShape` (imported lazily from `operations.csg` to avoid circular imports).
2. Calls `effective.voxelize(self.shell_thickness)` to obtain all block positions.
3. If `pass_normals=True` and positions is non-empty, evaluates `surface_normal_batch` on all positions and stores results in `ctx.normals`.
4. Iterates positions, calls `material.select_block(position, rng=ctx.rng)` for each, and calls `ctx.set(pos, block)`.

**Note:** `select_block` is currently called without the `normal` argument in `ShapeComponent.build` (`litematica/core/component.py:237–239`). Normals are stored in `ctx.normals` for use by pass-1 components rather than being fed directly into `select_block`. This is a design choice that keeps the pass-0 hot path simple.

### Usage

```python
from litematica.core.component import ShapeComponent, BuildContext
from litematica.core.transform import Transform
from litematica.core.material import SingleBlockMaterial
import random

# Assuming a Box shape is available (from litematica.shapes)
from litematica.shapes import Box

shape = Box(width=10.0, height=5.0, depth=8.0)
material = SingleBlockMaterial("minecraft:stone_bricks")
transform = Transform.translation(100.0, 64.0, -50.0)

comp = ShapeComponent(
    shape=shape,
    material=material,
    transform=transform,
    shell_thickness=1.5,  # hollow shell
    name="main_hall_walls",
)

ctx = BuildContext(rng=random.Random(42))
comp.build(ctx)
print(f"Placed {len(ctx.blocks)} blocks")
```

---

## Class: `FunctionComponent`

**Source:** `litematica/core/component.py:248–276`

Wraps a `Callable[[BuildContext], None]` as a component. Useful for procedural decoration logic that does not map cleanly to a geometric shape — farm layouts, torch placement patterns, sign writing, etc.

### Constructor

```python
FunctionComponent(
    fn: Callable[[BuildContext], None],
    passes: Tuple[int, ...] = (0,),
    name: str = "",
)
```

Note that `FunctionComponent` defines `__init__` explicitly rather than relying on `@dataclass` default generation, because the `passes` parameter shadows a property name. (`litematica/core/component.py:261–269`)

### Usage

```python
from litematica.core.component import FunctionComponent, BuildContext

def place_torches(ctx: BuildContext) -> None:
    # Place a torch every 5 blocks along X
    for x in range(0, 50, 5):
        ctx.set((x, 65, 0), "minecraft:wall_torch")

torch_comp = FunctionComponent(fn=place_torches, name="torch_row")
```

### Multi-pass example

```python
def fix_pane_connections(ctx: BuildContext) -> None:
    """Pass-1: rewrite glass pane block states based on neighbours."""
    pane_id = "minecraft:glass_pane"
    connectable = {pane_id, "minecraft:stone", "minecraft:stone_bricks"}
    for pos in list(ctx.blocks.keys()):
        if ctx.get_id(pos) == pane_id:
            conn = ctx.is_connectable(pos, connectable)
            ctx.set(pos, f"minecraft:glass_pane[north={conn['north']},south={conn['south']},"
                         f"east={conn['east']},west={conn['west']}]")

pane_fixer = FunctionComponent(fn=fix_pane_connections, passes=(1,), name="pane_connection_fix")
```

---

## Class: `ImportedRegionComponent`

**Source:** `litematica/core/component.py:283–308`

**Registry key:** `"imported_region"`

Places a pre-loaded `Dict[Vec3Int, BlockState]` block dictionary into the scene at an optional offset. Air blocks are skipped — they would silently overwrite previously placed blocks, which is almost never the desired behaviour. (`litematica/core/component.py:303–308`)

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `blocks` | `Dict[Vec3Int, BlockState]` | `{}` | Block data in local coordinates (origin at 0) |
| `offset` | `Vec3Int` | `(0, 0, 0)` | World-space offset applied to every position |
| `_passes` | `Tuple[int, ...]` | `(0,)` | Pass indices |

### Usage

```python
from litematica.core.component import ImportedRegionComponent, BuildContext
from litematica.core.types import BlockState

region_blocks = {
    (0, 0, 0): BlockState("minecraft:oak_planks"),
    (1, 0, 0): BlockState("minecraft:oak_planks"),
    (0, 1, 0): BlockState("minecraft:glass_pane"),
}

comp = ImportedRegionComponent(
    blocks=region_blocks,
    offset=(50, 64, -10),
)

ctx = BuildContext()
comp.build(ctx)
```

---

## Class: `StampComponent`

**Source:** `litematica/core/component.py:524–571`

**Registry key:** `"stamp"`

Loads a `.litematic` file lazily on the first `build()` call and stamps its blocks into the scene. Supports:

- Y-axis clockwise rotation in 90° increments
- Z-mirror (flip across the XY plane)
- Arbitrary world-space offset

The file is cached in the module-level `_STAMP_CACHE: Dict[(path, mtime), blocks]` so repeated stamps of the same file (e.g., stamping a window pattern 20 times) parse the NBT only once per file-modification-time combination. (`litematica/core/component.py:496–517`)

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `path` | `str` | required | Absolute or relative path to the `.litematic` file |
| `offset` | `Vec3Int` | `(0, 0, 0)` | World-space translation applied after rotation/mirror |
| `rotation` | `int` | `0` | Clockwise Y-rotation in degrees: 0, 90, 180, or 270 |
| `mirror` | `bool` | `False` | If `True`, mirror across XY plane (flip Z) before rotation |
| `_passes` | `Tuple[int, ...]` | `(0,)` | Pass indices |

### Build algorithm

**Source:** `litematica/core/component.py:556–571`

For each non-air block `(x, y, z, bs)` in the loaded file:
1. If `mirror=True`: apply `_mirror_position` (flip Z) and `_mirror_block_state` (swap north↔south facing).
2. If `rotation != 0`: apply `_rotate_position` (CW Y-rotation) and `_rotate_block_state`.
3. Add `offset`.
4. Call `ctx.set`.

### Block rotation system

**Source:** `litematica/core/component.py:316–467`

`_rotate_block_state` handles three categories of blocks:

| Block category | Detection | Rotation applied |
|---|---|---|
| Stairs (all wood/stone variants) | `"_stairs"` in `block.id` | `facing` property rotated CW via `_FACING_ROTATE_CW` |
| Wall signs | `"_wall_sign"` in `block.id` | `facing` property rotated CW |
| Standing signs | `block.id.endswith("_sign")` | `rotation` property incremented by `4 * times` mod 16 |
| Exact-match table | `block.id in BLOCK_ROTATION_TABLE` | Entries rotated per `BLOCK_ROTATION_TABLE` |
| Unknown blocks with `facing` | fallback | Position rotated; `facing` not changed; `warnings.warn` issued once per block ID |

`BLOCK_ROTATION_TABLE` covers: hoppers, chests, trapped chests, furnaces, smokers, blast furnaces, dispensers, droppers, observers, repeaters, comparators, pistons, sticky pistons, all wood-type doors, and all wood-type trapdoors. (`litematica/core/component.py:327–390`)

### Extending `BLOCK_ROTATION_TABLE`

```python
from litematica.core.component import BLOCK_ROTATION_TABLE, _FACING_ROTATE_CW

# Add a modded block with a facing property
BLOCK_ROTATION_TABLE["mymod:custom_machine"] = {
    "facing": _FACING_ROTATE_CW,
}
```

### Usage

```python
from litematica.core.component import StampComponent, BuildContext
import random

# Stamp a saved building at four rotations to create a symmetrical layout
ctx = BuildContext(rng=random.Random(0))

for rotation, offset in [(0, (0, 64, 0)), (90, (32, 64, 0)),
                          (180, (32, 64, 32)), (270, (0, 64, 32))]:
    stamp = StampComponent(
        path="saved/corner_tower.litematic",
        offset=offset,
        rotation=rotation,
    )
    stamp.build(ctx)

print(f"Total blocks: {len(ctx.blocks)}")
```

---

## Block Position Helper Functions

These module-level functions are used internally by `StampComponent` and are exported for users who need the same logic in `FunctionComponent` implementations.

### `_rotate_position(x, y, z, times) -> Vec3Int`

Rotates an integer position CW around the Y axis `times × 90°`. One CW rotation maps `(x, y, z) → (z, y, -x)`. (`litematica/core/component.py:470–478`)

### `_mirror_position(x, y, z) -> Vec3Int`

Mirrors across the XY plane by negating Z: `(x, y, z) → (x, y, -z)`. (`litematica/core/component.py:481–483`)

### `_mirror_block_state(bs) -> BlockState`

If `bs` has a `facing` property, swaps `"north"` ↔ `"south"`. Other directions are unchanged. (`litematica/core/component.py:486–492`)

---

## Design Notes

**Pass ordering is the conflict-resolution mechanism.** When two components write to the same block position, the later one wins. Pass-0 components run in insertion order; pass-1 components then have the opportunity to read the final pass-0 state and rewrite blocks as needed. This is the intended pattern for connection-aware blocks.

**Circular import avoidance.** `ShapeComponent.build` imports `TransformedShape` from `operations.csg` lazily inside the method body rather than at module load time. (`litematica/core/component.py:218`). Similarly, `_load_stamp_blocks` imports from `litematica.import_.litematic` lazily. This prevents circular dependency chains at import time while keeping the types decoupled.

**`_STAMP_CACHE` keyed by mtime.** The stamp cache uses `(path, mtime)` as the key (`litematica/core/component.py:509`). If the `.litematic` file changes on disk, the mtime changes and the cache entry is replaced. This means iterating over stamps within a single build is safe, but long-running processes that modify stamp files between builds will see the updated version automatically.

**Air block skipping in `ImportedRegionComponent` and `StampComponent`.** Both components skip `minecraft:air` blocks (`litematica/core/component.py:305`, `litematica/core/component.py:561`). This is the "painter's algorithm" — each component adds only non-transparent blocks, allowing multiple components to layer without one accidentally erasing another's geometry.

**`_ROTATION_WARNED` set.** To avoid flooding logs during large builds, `_rotate_block_state` emits a `warnings.warn` for unrecognised blocks with a `facing` property only once per block ID per process run. Extend `BLOCK_ROTATION_TABLE` to suppress these warnings and get correct rotation. (`litematica/core/component.py:456–465`)

**`metadata` dict for cross-component communication.** `BuildContext.metadata` is an untyped `Dict[str, Any]` that components can use to share arbitrary state. For example, a pass-0 component might record which positions are "interior" vs. "exterior" so a pass-1 component can decide which face direction to use for torch placement. No built-in components use `metadata` yet; it is an extension hook.

---

## Cross-references

- [shape.md](./shape.md) — `BaseShape.voxelize` and `surface_normal_batch` are called from `ShapeComponent.build`
- [material.md](./material.md) — `Material.select_block` is called from `ShapeComponent.build`
- [transform.md](./transform.md) — `Transform.is_identity()` controls whether a `TransformedShape` wrapper is created
- [types.md](./types.md) — `BlockState`, `Vec3Int`, `AIR`, `to_block_state` are used throughout
- `litematica/operations/csg.py` — `TransformedShape` is the lazy import in `ShapeComponent.build`
- `litematica/import_/litematic.py` — `_load_blocks_from_schematic` is the lazy import in `StampComponent._load_stamp_blocks`
