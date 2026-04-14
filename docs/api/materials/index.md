# Materials — API Reference

> **Diataxis:** Reference + Explanation

## Overview

The materials layer translates abstract surface positions into concrete Minecraft `BlockState` values. Every material class implements the `Material` protocol (`litematica/core/material.py:27`), which means any object exposing a `select_block` method can be used anywhere the framework accepts a material — in `Scene.add`, in `ShapeComponent`, or composed inside `LayeredMaterial` and `SlopeAwareMaterial`.

The `litematica.materials` package re-exports all public symbols from two sub-modules:

| Symbol | Source | Purpose |
|---|---|---|
| `PRESETS` | `presets.py` | Dict of 39 named `WeightedBlockMaterial` instances |
| `get_preset(name)` | `presets.py` | Look up a preset by name with normalisation |
| `list_presets()` | `presets.py` | Print all presets and their descriptions to stdout |
| `normalise_preset_name(name)` | `presets.py` | Lowercase + underscore normalisation |
| `LayeredMaterial` | `smart.py` | Normal-aware top/side/bottom delegation |
| `SlopeAwareMaterial` | `smart.py` | Slope-based full block / stair / slab selection |
| `SeamComponent` | `smart.py` | Pass-1 corner and edge trim rewriter |

Source: `litematica/materials/__init__.py:14-29`

---

## The `Material` Protocol Contract

```python
# litematica/core/material.py:27-66
from typing import Protocol, runtime_checkable, ClassVar
import random
from litematica.core.types import Vec3, BlockState

@runtime_checkable
class Material(Protocol):
    material_name: ClassVar[str]

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        ...
```

**Contract obligations:**

- `material_name` — a class-level string identifying the material type (used by the registry and serialisation layer).
- `select_block` — called once per voxel during Scene build. May receive `normal` (an outward unit vector) when `ShapeComponent` is constructed with `pass_normals=True`; must silently ignore `normal` when not needed.
- Returning a bare `str` block ID is supported by callers via `to_block_state()`, but returning a `BlockState` directly is preferred because it carries block-state properties (`facing`, `type`, `half`, etc.).

**Thread safety:** `rng` is the scene-level `random.Random` instance. Do not replace or re-seed it inside `select_block`.

---

## Choosing a Material Class

| Situation | Recommended class |
|---|---|
| Solid or hollow shape, single block type | `SingleBlockMaterial` (core) |
| Weighted random block mix (texturing) | `WeightedBlockMaterial` via `get_preset()` |
| Blend two palettes along X/Y/Z | `GradientMaterial` (core) |
| Different blocks on top vs. side vs. bottom | `LayeredMaterial` |
| Smooth slope → stairs/slabs at surface | `SlopeAwareMaterial` |
| Post-process corner/edge trim on placed blocks | `SeamComponent` (pass-1 Component) |

---

## Quick Start

```python
from litematica.materials import get_preset, LayeredMaterial
from litematica.core.material import SingleBlockMaterial

# Plain preset
cobble = get_preset("plain")

# Layered: grass on top, dirt on sides, stone on bottom
layered = LayeredMaterial(
    top=SingleBlockMaterial("minecraft:grass_block"),
    side=SingleBlockMaterial("minecraft:dirt"),
    bottom=SingleBlockMaterial("minecraft:stone"),
    threshold=0.7,
)
```

---

## Cross-references

- `Component` protocol and `BuildContext` — see [`docs/api/core/component.md`](../core/component.md)
- `Scene.add` and voxelisation pipeline — see [`docs/api/scene/scene.md`](../scene/scene.md)
- Preset catalogue — see [`presets.md`](presets.md)
- Smart materials in depth — see [`smart.md`](smart.md)
