# `litematica/core/material.py` — Material System

> **Diataxis type:** Reference

## Overview

`material.py` defines how Minecraft blocks are selected for each voxel position during scene building. The design separates the **block-selection policy** (material) from the **geometry** (shape) so that the same shape can be rendered with different blocks simply by swapping the material, and the same material can be reused across shapes.

The module establishes a `Material` protocol — a structural interface checked at runtime via `@runtime_checkable` — so that any class with a `select_block` method qualifies as a material without explicit inheritance. Three concrete implementations are provided:

- `SingleBlockMaterial` — always returns the same block. Zero-cost after construction.
- `WeightedBlockMaterial` — randomly selects from a weighted palette. Weights are normalised at construction time.
- `GradientMaterial` — interpolates between two sub-materials along a spatial axis using probabilistic blending.

All three implementations accept an optional `normal: Vec3 | None` parameter in `select_block`, enabling future orientation-aware materials (e.g., facing-specific blocks on sloped surfaces) without breaking the protocol. The `rng: random.Random | None` parameter allows callers to supply a seeded RNG for fully reproducible builds.

Source file: `litematica/core/material.py`

---

## Class Diagram

```mermaid
classDiagram
    class Material {
        <<Protocol>>
        +material_name: str
        +select_block(position, normal, rng) BlockState
    }

    class SingleBlockMaterial {
        +material_name = "single"
        +block_id: BlockLike
        -_block_state: BlockState
        +select_block(position, normal, rng) BlockState
    }

    class WeightedBlockMaterial {
        +material_name = "weighted"
        +name: str
        +description: str
        +blocks: List[BlockDef]
        -_block_states: List[BlockState]
        -_weights: List[float]
        +select_block(position, normal, rng) BlockState
        +to_dict() dict
        +from_dict(data) WeightedBlockMaterial
    }

    class GradientMaterial {
        +material_name = "gradient"
        +material_a: Material
        +material_b: Material
        +axis: int
        +start: float
        +end: float
        +select_block(position, normal, rng) BlockState
        +to_dict() dict
        +from_dict(data) GradientMaterial
        +vertical(a, b, start, end) GradientMaterial
        +horizontal_x(a, b, start, end) GradientMaterial
        +horizontal_z(a, b, start, end) GradientMaterial
    }

    Material <|.. SingleBlockMaterial : implements
    Material <|.. WeightedBlockMaterial : implements
    Material <|.. GradientMaterial : implements
    GradientMaterial --> Material : material_a
    GradientMaterial --> Material : material_b
```

Evidence: `litematica/core/material.py:26–243`

---

## Protocol: `Material`

**Source:** `litematica/core/material.py:26–66`

```python
@runtime_checkable
class Material(Protocol):
    material_name: ClassVar[str]

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState: ...
```

`@runtime_checkable` enables `isinstance(obj, Material)` checks in scene loaders and YAML deserializers. Any class satisfying the structural interface — a `material_name` class variable and a `select_block` method — qualifies, regardless of inheritance.

### `select_block` parameter semantics

| Parameter | Type | Description |
|---|---|---|
| `position` | `Vec3` | World-space `(x, y, z)` of the block being placed |
| `normal` | `Vec3 \| None` | Unit outward surface normal; `None` unless `ShapeComponent.pass_normals=True` |
| `rng` | `random.Random \| None` | Seeded RNG for reproducibility; implementations create one if `None` |

Returns a `BlockState`. Implementations must accept and silently ignore `normal` if they do not use it.

---

## Type alias: `BlockDef`

```python
BlockDef = Tuple[BlockLike, float]
```

A `(block_id_or_state, weight)` pair used in `WeightedBlockMaterial.blocks`. (`litematica/core/material.py:22`)

---

## Class: `SingleBlockMaterial`

**Source:** `litematica/core/material.py:224–243`

The simplest material: always returns the same block. The `block_id` is normalised to a `BlockState` once in `__post_init__` so `select_block` has zero allocation cost at call time.

### Fields

| Field | Type | Description |
|---|---|---|
| `block_id` | `BlockLike` | The block to always return; accepts a string or `BlockState` |

### Usage

```python
from litematica.core.material import SingleBlockMaterial
from litematica.core.types import BlockState

# From a string
stone = SingleBlockMaterial("minecraft:stone")

# From a full BlockState with properties
stair = SingleBlockMaterial(BlockState("minecraft:oak_stairs", facing="north", half="bottom"))

block = stone.select_block(position=(10.0, 64.0, -5.0))
# Returns BlockState("minecraft:stone") every time
```

---

## Class: `WeightedBlockMaterial`

**Source:** `litematica/core/material.py:69–130`

Randomly selects from a weighted palette. Weights are normalised to sum to 1.0 in `__post_init__` so the original weight values can be any positive numbers (ratios, percentages, counts).

### Fields

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Human-readable name for the material |
| `description` | `str` | Description for UI / YAML display |
| `blocks` | `List[BlockDef]` | List of `(block, weight)` pairs |

### Validation

`__post_init__` raises `ValueError` if:
- `blocks` is empty (`litematica/core/material.py:92`)
- Total weight is not positive (`litematica/core/material.py:95`)

### Methods

#### `select_block`

```python
def select_block(
    self,
    position: Vec3,
    normal: Vec3 | None = None,
    rng: random.Random | None = None,
) -> BlockState: ...
```

Uses `rng.choices` with pre-normalised weights to select one block. If `rng` is `None`, a fresh unseeded `random.Random()` is created — this produces non-reproducible output. Pass a seeded RNG via `BuildContext.rng` for reproducible scenes. (`litematica/core/material.py:100–109`)

#### `to_dict() -> dict`

Serialises to a dictionary compatible with YAML scene export. (`litematica/core/material.py:111–121`)

#### `WeightedBlockMaterial.from_dict(data: dict) -> WeightedBlockMaterial`

Deserialises from the dictionary format. (`litematica/core/material.py:123–130`)

### Usage

```python
from litematica.core.material import WeightedBlockMaterial
import random

cobble_mix = WeightedBlockMaterial(
    name="cobblestone_mix",
    description="Weathered stone wall",
    blocks=[
        ("minecraft:cobblestone", 6),
        ("minecraft:mossy_cobblestone", 3),
        ("minecraft:stone", 1),
    ],
)

rng = random.Random(42)  # seeded for reproducibility
block = cobble_mix.select_block(position=(0.0, 64.0, 0.0), rng=rng)
# Returns one of the three block types with the specified probability
```

---

## Class: `GradientMaterial`

**Source:** `litematica/core/material.py:133–221`

Blends between two sub-materials along a spatial axis using probabilistic interpolation. At position `start` along the chosen axis, `material_a` is selected with probability 1.0; at `end`, `material_b` is selected with probability 1.0; between them the probability transitions linearly.

The interpolation is **stochastic**: a random number is drawn and compared against the interpolation factor `t` at each block position. This produces a natural-looking gradient without sharp boundaries, while remaining deterministic when a seeded RNG is supplied.

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `material_a` | `Material` | required | Material used at `start` (and below) |
| `material_b` | `Material` | required | Material used at `end` (and above) |
| `axis` | `int` | `1` | Axis index: 0=X, 1=Y (height), 2=Z |
| `start` | `float` | `0.0` | Axis coordinate where `material_a` dominates |
| `end` | `float` | `10.0` | Axis coordinate where `material_b` dominates |

### Factory class-methods

#### `GradientMaterial.vertical(material_a, material_b, start, end)`

```python
grad = GradientMaterial.vertical(stone_mat, snow_mat, start=60.0, end=80.0)
```

Creates a Y-axis gradient (most common for height-based transitions). (`litematica/core/material.py:205–209`)

#### `GradientMaterial.horizontal_x(material_a, material_b, start, end)`

X-axis gradient. (`litematica/core/material.py:211–215`)

#### `GradientMaterial.horizontal_z(material_a, material_b, start, end)`

Z-axis gradient. (`litematica/core/material.py:217–221`)

### `select_block`

```python
def select_block(
    self,
    position: Vec3,
    normal: Vec3 | None = None,
    rng: random.Random | None = None,
) -> BlockState: ...
```

Computes `t = clamp((position[axis] - start) / (end - start), 0, 1)`, draws `rng.random()`, and delegates to `material_b` if the random value is less than `t`, otherwise to `material_a`. (`litematica/core/material.py:151–172`)

When `end == start`, `t` is fixed to `0.5` to avoid a division-by-zero (`litematica/core/material.py:162`).

### Serialization

`to_dict` delegates to sub-material `to_dict` methods. `from_dict` calls `_dict_to_material` from `litematica.scene.serialization` (imported lazily to avoid circular imports at module load time). (`litematica/core/material.py:174–202`)

### Usage

```python
from litematica.core.material import (
    GradientMaterial,
    SingleBlockMaterial,
    WeightedBlockMaterial,
)
import random

grass_mat = SingleBlockMaterial("minecraft:grass_block")
snow_mat  = SingleBlockMaterial("minecraft:snow_block")

# Transition from grass at y=64 to snow at y=80
mountain_mat = GradientMaterial.vertical(
    material_a=grass_mat,
    material_b=snow_mat,
    start=64.0,
    end=80.0,
)

rng = random.Random(0)
for y in [64, 70, 76, 80]:
    block = mountain_mat.select_block(position=(0.0, float(y), 0.0), rng=rng)
    print(f"y={y}: {block.id}")
# At y=64: almost always grass
# At y=72: roughly 50/50 mix
# At y=80+: almost always snow
```

---

## Design Notes

**Protocol vs. ABC.** The `Material` protocol uses structural subtyping rather than explicit inheritance. This allows the 39 material presets in `litematica/materials/` to implement the interface without importing from `core` (reducing coupling), and allows third-party materials to satisfy the protocol without modification.

**Normalisation at construction time.** `WeightedBlockMaterial` normalises weights to `[0, 1]` in `__post_init__` and stores `BlockState` objects rather than re-coercing strings on every `select_block` call. This trades a small up-front allocation for zero overhead in the hot path.

**RNG lifecycle.** The `rng` parameter flows from `BuildContext.rng` through `ShapeComponent.build` into each `select_block` call. When `rng` is `None`, concrete implementations create a new unseeded `random.Random()`, producing non-reproducible results. For reproducible output, seed `BuildContext.rng` before building the scene.

**Normal-aware materials.** The `normal: Vec3 | None` parameter is forwarded from `ShapeComponent` when `pass_normals=True`. Current implementations (`SingleBlockMaterial`, `WeightedBlockMaterial`, `GradientMaterial`) accept and ignore it. Future implementations (e.g., a `SlopeAwareMaterial` that places different blocks on flat vs. vertical faces) may branch on this value.

**Gradient edge case.** When `end == start`, the gradient degenerates to a 50/50 probabilistic blend. If a sharp boundary at a fixed axis position is desired, set `end = start + epsilon` and choose a small epsilon.

---

## Cross-references

- [types.md](./types.md) — `BlockState`, `BlockLike`, `to_block_state`, `Vec3`
- [component.md](./component.md) — `ShapeComponent.material`; `BuildContext.rng` seeds material selection
- `litematica/materials/` — 39 pre-built `WeightedBlockMaterial` instances organised by theme
