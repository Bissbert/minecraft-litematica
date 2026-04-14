# Lighting Analysis — API Reference

> **Diataxis:** Reference + Explanation

## Overview

`litematica.analysis.lighting` provides a simplified simulation of Minecraft's block-light propagation. It computes light levels for every position in a voxelised scene using a BFS (breadth-first search) algorithm and exposes a higher-level function to identify positions where hostile mobs can spawn.

**Dependency:** Requires `numpy`. The array returned by `compute_light_levels` is a 3-D `int8` numpy array.

Source: `litematica/analysis/lighting.py`

---

## Block Classification Tables

### `LIGHT_SOURCES`

```python
# litematica/analysis/lighting.py:28-49
LIGHT_SOURCES: dict[str, int]
```

Maps block IDs to their block-light emission level (1–15). Used to seed the BFS queue.

| Block ID | Emission |
|---|---|
| `minecraft:glowstone` | 15 |
| `minecraft:sea_lantern` | 15 |
| `minecraft:lava` | 15 |
| `minecraft:lantern` | 15 |
| `minecraft:jack_o_lantern` | 15 |
| `minecraft:shroomlight` | 15 |
| `minecraft:beacon` | 15 |
| `minecraft:campfire` | 15 |
| `minecraft:conduit` | 15 |
| `minecraft:torch` | 14 |
| `minecraft:wall_torch` | 14 |
| `minecraft:end_rod` | 14 |
| `minecraft:soul_torch` | 10 |
| `minecraft:soul_wall_torch` | 10 |
| `minecraft:soul_lantern` | 10 |
| `minecraft:soul_campfire` | 10 |
| `minecraft:redstone_torch` | 7 |
| `minecraft:amethyst_cluster` | 5 |
| `minecraft:magma_block` | 3 |
| `minecraft:end_portal_frame` | 1 |

### `TRANSPARENT`

```python
# litematica/analysis/lighting.py:51-98
TRANSPARENT: set[str]
```

Block IDs that light can propagate through. Includes air variants, glass, glass pane, water, all leaf species, torches, lanterns, rails, redstone wire, and all carpet colours. Tinted glass is **not** in this set (it blocks light).

### `LIGHT_ATTENUATORS`

```python
# litematica/analysis/lighting.py:101-104
LIGHT_ATTENUATORS: set[str] = {
    "minecraft:water",
    "minecraft:ice",
}
```

Blocks in `TRANSPARENT` that additionally cost 2 light levels per step instead of 1.

---

## `compute_light_levels`

```python
# litematica/analysis/lighting.py:132-202
def compute_light_levels(
    blocks: Dict[Vec3Int, BlockState],
    bounds: Tuple[Vec3Int, Vec3Int],
) -> np.ndarray:
```

BFS-based block-light propagation over the input block map.

### Parameters

| Parameter | Type | Description |
|---|---|---|
| `blocks` | `Dict[Vec3Int, BlockState]` | Voxelised block map, e.g. from `Scene.voxelize()` |
| `bounds` | `Tuple[Vec3Int, Vec3Int]` | `((min_x, min_y, min_z), (max_x, max_y, max_z))` tight AABB |

### Returns

A 3-D `numpy.int8` array of shape `(nx, ny, nz)` where:

```
nx = max_x - min_x + 1
ny = max_y - min_y + 1
nz = max_z - min_z + 1
```

Index a world position `(x, y, z)` as:

```python
grid[x - min_x, y - min_y, z - min_z]
```

Light levels outside the AABB are implicitly 0 (not stored in the array).

### Algorithm

```mermaid
flowchart TD
    START["compute_light_levels(blocks, bounds)"]
    INIT["Allocate int8 grid\n(nx, ny, nz) = 0"]
    SEED["For each block in blocks:\n  emission = LIGHT_SOURCES.get(block.id, 0)\n  if emission > current grid value:\n    grid[pos] = emission\n    enqueue (gx, gy, gz, emission)"]
    BFS_LOOP{"queue empty?"}
    DEQUEUE["Dequeue (gx, gy, gz, level)"]
    LEVEL_CHECK{"level <= 1?"}
    SKIP["Skip (cannot propagate further)"]
    NEIGHBORS["For each of 6 neighbors (dx,dy,dz in ±1):"]
    BOUNDS{"In grid bounds?"}
    OOB["Skip"]
    OPAQUE{"block_id in TRANSPARENT\nOR in LIGHT_SOURCES?"}
    BLOCK["Skip (opaque)"]
    COST{"block_id in\nLIGHT_ATTENUATORS?"}
    COST_2["cost = 2"]
    COST_1["cost = 1"]
    NEW_LEVEL["new_level = max(0, level - cost)"]
    IMPROVE{"new_level >\ngrid[neighbor]?"}
    UPDATE["grid[neighbor] = new_level\nenqueue if new_level > 1"]
    DONE["Return grid"]

    START --> INIT --> SEED --> BFS_LOOP
    BFS_LOOP -->|"no"| DONE
    BFS_LOOP -->|"yes"| DEQUEUE --> LEVEL_CHECK
    LEVEL_CHECK -->|"yes"| SKIP --> BFS_LOOP
    LEVEL_CHECK -->|"no"| NEIGHBORS --> BOUNDS
    BOUNDS -->|"no"| OOB --> NEIGHBORS
    BOUNDS -->|"yes"| OPAQUE
    OPAQUE -->|"no (opaque)"| BLOCK --> NEIGHBORS
    OPAQUE -->|"yes"| COST
    COST -->|"yes"| COST_2 --> NEW_LEVEL
    COST -->|"no"| COST_1 --> NEW_LEVEL
    NEW_LEVEL --> IMPROVE
    IMPROVE -->|"no"| NEIGHBORS
    IMPROVE -->|"yes"| UPDATE --> NEIGHBORS
```

*Caption: BFS light propagation. Sources are seeded into the queue at their emission level. Each BFS step decrements the level by 1 (or 2 for attenuating transparent blocks) and propagates only through transparent cells. Opaque non-source cells terminate propagation.*

Evidence: `litematica/analysis/lighting.py:158-201`

### Key Simplifications vs. Vanilla

This implementation is a reasonable approximation but differs from vanilla Minecraft in a few ways:

| Aspect | This implementation | Vanilla Minecraft |
|---|---|---|
| Sky light | Not modelled | Propagates from sky down through transparent blocks |
| Attenuation | Water and ice cost 2; all other transparent blocks cost 1 | More block-specific attenuation table |
| Block bounds | Only blocks within the AABB are considered | Propagates into neighbouring chunks |
| Emission accuracy | LIGHT_SOURCES table; `amethyst_cluster` at 5 (ignores growth stage) | Stage-dependent for some blocks |

For farm lighting analysis and structure review purposes, these simplifications are acceptable.

---

## `find_dark_spawn_spots`

```python
# litematica/analysis/lighting.py:205-257
def find_dark_spawn_spots(
    scene_or_blocks: Scene | Dict[Vec3Int, BlockState],
    threshold: int = 7,
) -> List[Vec3Int]:
```

Identifies positions in the structure where hostile mobs could spawn under vanilla rules (light level strictly less than `threshold`).

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `scene_or_blocks` | `Scene` or `BlockMap` | required | Source data |
| `threshold` | `int` | `7` | Flag positions with light level `< threshold` |

### Returns

A `list[tuple[int, int, int]]` sorted by `(y, x, z)` — ascending Y first so the lowest dark spots appear at the head of the list.

### Spawn Eligibility Rules

A position `(x, y, z)` is included if:

1. The block at `(x, y, z)` is an air block (`minecraft:air`, `minecraft:cave_air`, or `minecraft:void_air`).
2. The block directly below at `(x, y-1, z)` is present in the block map AND is not in `TRANSPARENT` (i.e. it is an opaque solid surface).
3. The light level at `(x, y, z)` is strictly less than `threshold` (default 7).

These rules mirror vanilla Minecraft's surface mob-spawning check: an air block resting on a solid opaque floor with insufficient light.

Source: `litematica/analysis/lighting.py:205-257`

---

## Usage Examples

### Basic spawn spot detection

```python
from litematica.templates.farms.cactus_channel import CactusFarm
from litematica.analysis import find_dark_spawn_spots

farm = CactusFarm(mode="channel", width=20, depth=20, layers=1, output_name="test")
scene = farm.build()

dark = find_dark_spawn_spots(scene)
if dark:
    print(f"Found {len(dark)} potential spawn spots:")
    for x, y, z in dark[:10]:
        print(f"  ({x}, {y}, {z})")
else:
    print("No dark spawn spots found.")
```

### Manual light level inspection

```python
from litematica.analysis.lighting import compute_light_levels, LIGHT_SOURCES
from litematica.analysis.lighting import _bounds_of

scene = ...  # build a scene
blocks = scene.voxelize()
bounds = _bounds_of(blocks)
grid = compute_light_levels(blocks, bounds)

(min_x, min_y, min_z), _ = bounds

# Check light at a specific position
x, y, z = 5, 3, 10
level = int(grid[x - min_x, y - min_y, z - min_z])
print(f"Light at ({x},{y},{z}): {level}")
```

### Varying the spawn threshold

```python
# Stricter check: no positions with light < 10 (useful for bee farms or
# areas where even neutral mobs should not spawn)
dark = find_dark_spawn_spots(scene, threshold=10)
```

---

## Integration with Preview

Light level data can be combined with the preview renderer to produce an annotated image:

```python
from litematica.preview import render_top_down
from litematica.analysis import find_dark_spawn_spots
from litematica.preview.palette import BLOCK_PALETTE

# Temporarily mark dark spots with a magenta sentinel for visual identification
blocks = scene.voxelize()
dark = find_dark_spawn_spots(blocks)

from litematica.core.types import BlockState
for pos in dark:
    blocks[pos] = BlockState("minecraft:magenta_wool")

render_top_down(blocks, "/tmp/dark_spots.png", scale=4)
```

---

## Cross-references

- Preview rendering — see [`docs/api/preview/index.md`](../preview/index.md)
- `BlockState` and `Vec3Int` types — see [`docs/api/core/types.md`](../core/types.md)
- Scene voxelisation — see [`docs/api/scene/scene.md`](../scene/scene.md)
- `Component` pipeline — see [`docs/api/core/component.md`](../core/component.md)
