# Smart Materials — API Reference

> **Diataxis:** Reference + Explanation

## Overview

The smart materials in `litematica/materials/smart.py` make block selection **normal-aware**: they inspect the outward surface normal at each voxel to choose orientation-appropriate blocks. This requires `ShapeComponent` to be created with `pass_normals=True` so the normals are populated in `BuildContext.normals` before `select_block` is called.

Three classes are provided:

| Class | Protocol role | Pass |
|---|---|---|
| `LayeredMaterial` | `Material` | Any (stateless) |
| `SlopeAwareMaterial` | `Material` | Any (stateless) |
| `SeamComponent` | `Component` | 0 + 1 |

Source: `litematica/materials/smart.py:1-13`

---

## Face Assignment Diagram

The diagram below shows how the Y component of the surface normal maps to face categories used by both `LayeredMaterial` and `SlopeAwareMaterial`.

```mermaid
flowchart TB
    subgraph FaceRegions["Surface Normal Y Zones"]
        TOP["TOP face\nn_y > +threshold\n(default: +0.7)"]
        SIDE["SIDE face\n|n_y| <= threshold"]
        BOTTOM["BOTTOM face\nn_y < -threshold\n(default: -0.7)"]
    end

    N["normal = (nx, ny, nz)"]
    N --> CHECK_POS{"ny > 0 AND\n|ny| > threshold?"}
    CHECK_POS -->|"yes"| TOP
    CHECK_POS -->|"no"| CHECK_NEG{"ny < 0 AND\n|ny| > threshold?"}
    CHECK_NEG -->|"yes"| BOTTOM
    CHECK_NEG -->|"no"| SIDE
```

*Caption: LayeredMaterial uses a single threshold (default 0.7) to split normals into three face zones. The threshold is the absolute value of the Y component, so a value of 0.7 corresponds to roughly 45 degrees from horizontal.*

Evidence: `litematica/materials/smart.py:56-67`

---

## `LayeredMaterial`

### Purpose

Picks one of three delegate materials — `top`, `side`, or `bottom` — based solely on the sign and magnitude of the surface normal's Y component. It does not emit blocks directly; it delegates to other `Material` instances.

### Signature

```python
# litematica/materials/smart.py:32-54
from dataclasses import dataclass
from typing import ClassVar
from litematica.core.material import Material
from litematica.core.types import BlockState, Vec3
import random

@dataclass
class LayeredMaterial:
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
        ...
```

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `top` | `Material` | required | Delegates when `normal[1] > threshold` |
| `side` | `Material` | required | Delegates for vertical faces and when `normal` is `None` |
| `bottom` | `Material` | required | Delegates when `normal[1] < -threshold` |
| `threshold` | `float` | `0.7` | Absolute Y-component cutoff (≈ 45 degrees from horizontal) |

### Decision Logic

```
if normal is None or |normal[1]| < threshold:
    → side.select_block(...)
elif normal[1] > 0:
    → top.select_block(...)
else:
    → bottom.select_block(...)
```

Source: `litematica/materials/smart.py:56-67`

### Example

```python
from litematica.materials import LayeredMaterial, get_preset
from litematica.core.material import SingleBlockMaterial

# A hill or dome: grassy top, stone sides, deepslate under
hill_material = LayeredMaterial(
    top=SingleBlockMaterial("minecraft:grass_block"),
    side=get_preset("natural_stone"),
    bottom=SingleBlockMaterial("minecraft:deepslate"),
    threshold=0.7,
)

# Use with a Sphere shape and normals enabled
from litematica.shapes.sphere import Sphere
from litematica.core.component import ShapeComponent
from litematica.core.transform import Transform

component = ShapeComponent(
    shape=Sphere(radius=10.0),
    material=hill_material,
    transform=Transform.identity(),
    pass_normals=True,   # required for LayeredMaterial to work
)
```

---

## `SlopeAwareMaterial`

### Purpose

Emits different Minecraft block types depending on the steepness of the surface. Flat surfaces get a full block; shallow slopes get stairs (with a computed `facing`); moderate slopes get slabs; near-vertical surfaces get the side block. This produces visually smooth terrain or curved walls.

### Signature

```python
# litematica/materials/smart.py:87-117
@dataclass
class SlopeAwareMaterial:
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
        ...
```

### Parameters

| Parameter | Type | Description |
|---|---|---|
| `flat_block` | `Material` | Material for near-horizontal surfaces (`\|n_y\| > 0.85`) |
| `side_block` | `Material` | Material for near-vertical surfaces (`\|n_y\| <= 0.2`) |
| `slab_block_id` | `str` | Minecraft block ID for the slab variant (e.g. `"minecraft:cobblestone_slab"`) |
| `stair_block_id` | `str` | Minecraft block ID for the stair variant (e.g. `"minecraft:cobblestone_stairs"`) |

### Decision Tree

```mermaid
flowchart TD
    START["select_block(position, normal, rng)"]
    START --> NULL{"normal is None?"}
    NULL -->|"yes"| SIDE_FALLBACK["return side_block.select_block(...)"]
    NULL -->|"no"| ABS{"abs(normal[1])"}

    ABS -->|"> 0.85"| FLAT["Full block\nflat_block.select_block(...)"]

    ABS -->|"0.5 < x <= 0.85"| STAIR_AXIS{"dominant\nhorizontal axis?\nabs(nx) >= abs(nz)?"}
    STAIR_AXIS -->|"X axis"| STAIR_X{"nx >= 0?"}
    STAIR_X -->|"yes"| FACE_EAST["facing = 'east'"]
    STAIR_X -->|"no"| FACE_WEST["facing = 'west'"]
    STAIR_AXIS -->|"Z axis"| STAIR_Z{"nz >= 0?"}
    STAIR_Z -->|"yes"| FACE_SOUTH["facing = 'south'"]
    STAIR_Z -->|"no"| FACE_NORTH["facing = 'north'"]
    FACE_EAST & FACE_WEST & FACE_SOUTH & FACE_NORTH --> STAIR_HALF{"ny >= 0?"}
    STAIR_HALF -->|"yes"| STAIR_BOT["half='bottom'\nStair block"]
    STAIR_HALF -->|"no"| STAIR_TOP["half='top'\nStair block"]

    ABS -->|"0.2 < x <= 0.5"| SLAB{"ny > 0?"}
    SLAB -->|"yes"| SLAB_BOT["Slab, type='bottom'"]
    SLAB -->|"no"| SLAB_TOP["Slab, type='top'"]

    ABS -->|"<= 0.2"| SIDE["Full block\nside_block.select_block(...)"]
```

*Caption: The SlopeAwareMaterial decision tree. The Y component of the outward surface normal drives which block type is emitted, and the dominant horizontal axis determines stair facing direction.*

Evidence: `litematica/materials/smart.py:125-158`

### Facing Direction Table

When a stair is emitted, the `facing` property is derived from the dominant horizontal normal component. `facing` in Minecraft represents the direction the open side of the stair faces.

| Dominant axis | Component sign | `facing` |
|---|---|---|
| X | positive (east) | `east` |
| X | negative (west) | `west` |
| Z | positive (south) | `south` |
| Z | negative (north) | `north` |

Source: `litematica/materials/smart.py:78-83`

### Example

```python
from litematica.materials import SlopeAwareMaterial, get_preset
from litematica.core.material import SingleBlockMaterial

slope_mat = SlopeAwareMaterial(
    flat_block=SingleBlockMaterial("minecraft:stone_bricks"),
    side_block=get_preset("fortress_gray"),
    slab_block_id="minecraft:stone_brick_slab",
    stair_block_id="minecraft:stone_brick_stairs",
)

# Pair with a large sphere and pass_normals=True
from litematica.shapes.sphere import Sphere
from litematica.core.component import ShapeComponent
from litematica.core.transform import Transform

component = ShapeComponent(
    shape=Sphere(radius=20.0),
    material=slope_mat,
    pass_normals=True,
)
```

---

## `SeamComponent`

### Purpose

`SeamComponent` is a **pass-1 `Component`**, not a `Material`. It runs after all pass-0 components have placed their blocks and rewrites specific block positions to achieve clean corner and edge trim without requiring the structural components to know about their neighbors.

**Pass 0:** Does nothing.
**Pass 1:** Scans every block whose ID is in `target_blocks`, counts how many of its four cardinal horizontal neighbors (N/S/E/W) are solid (present in `ctx.blocks`), and rewrites the block according to the rules below.

### Rewrite Rules

| Solid neighbor count | Perpendicular? | Action |
|---|---|---|
| 1 | N/A | Replace with `edge_id` |
| 2 | Yes (not N+S or E+W) | Replace with `corner_id` |
| Any other | N/A | Leave unchanged |

"Perpendicular" means the two neighbors are not opposite each other (north+south and east+west count as collinear, not a corner).

Source: `litematica/materials/smart.py:167-223`

### Signature

```python
# litematica/materials/smart.py:167-190
from dataclasses import dataclass
from typing import Set, Tuple
from litematica.core.component import BuildContext, Component

@dataclass
class SeamComponent(Component):
    target_blocks: Set[str]   # block IDs to scan for rewriting
    corner_id: str             # block ID to place at outer corners
    edge_id: str               # block ID to place at single-edge positions

    @property
    def passes(self) -> Tuple[int, ...]:
        return (0, 1)

    def build(self, ctx: BuildContext) -> None:
        ...
```

### Example

```python
from litematica.materials import SeamComponent
from litematica.scene.scene import Scene

scene = Scene(name="trimmed_wall", author="example")
# ... add structural components first (pass 0) ...

# SeamComponent runs in both passes; only does work in pass 1
scene.add_component(
    SeamComponent(
        target_blocks={"minecraft:stone_bricks"},
        corner_id="minecraft:chiseled_stone_bricks",
        edge_id="minecraft:stone_brick_slab",
    )
)
```

---

## Normal-Awareness Pipeline

For `LayeredMaterial` and `SlopeAwareMaterial` to receive surface normals, the following chain must be in place:

1. `ShapeComponent` is constructed with `pass_normals=True`.
2. During `build()`, `ShapeComponent` calls `shape.surface_normal_batch(positions)` and stores unit normals in `ctx.normals`.
3. The material's `select_block` is called with the normal forwarded from `ctx.normals[pos]`.

Without `pass_normals=True`, `normal` arrives as `None` and both smart materials fall back to their `side` / `side_block` delegates.

Source: `litematica/core/component.py:199-239`

---

## Cross-references

- `Material` protocol — see [`index.md`](index.md)
- Preset catalogue — see [`presets.md`](presets.md)
- `Component` and `BuildContext` — see [`docs/api/core/component.md`](../core/component.md)
- Scene assembly — see [`docs/api/scene/scene.md`](../scene/scene.md)
