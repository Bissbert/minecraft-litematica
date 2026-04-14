# Core Layer — API Reference

> **Diataxis type:** Reference

The `litematica/core/` package is the foundation on which every other part of the framework is built. It defines the primitive vocabulary — types, geometry, transforms, materials, and components — that all shapes, templates, and export pipelines consume.

## Module Map

```mermaid
flowchart LR
    subgraph core["litematica/core/"]
        T["types.py\nBlockState · Vec3 · AIR"]
        S["shape.py\nBaseShape · ShapeParameter\nvoxelize · SDF"]
        TR["transform.py\nTransform (4×4 matrix)"]
        M["material.py\nMaterial protocol\nSingleBlockMaterial\nWeightedBlockMaterial\nGradientMaterial"]
        C["component.py\nBuildContext · Component\nShapeComponent\nFunctionComponent\nImportedRegionComponent\nStampComponent"]
    end

    T --> S
    T --> TR
    T --> M
    T --> C
    S --> C
    TR --> C
    M --> C
```

_Each arrow represents a direct import dependency. `types.py` has no internal dependencies and is consumed by all other modules._

## Pages in This Section

| Module | Description |
|---|---|
| [types.md](./types.md) | `BlockState`, `BlockLike`, `to_block_state`, `AIR`, `Vec3`, `Vec3Int` |
| [shape.md](./shape.md) | `BaseShape`, `ShapeParameter`, SDF evaluation, voxelization, surface normals |
| [transform.md](./transform.md) | `Transform` — homogeneous 4×4 matrix, composition, (de)serialization |
| [material.md](./material.md) | `Material` protocol, `SingleBlockMaterial`, `WeightedBlockMaterial`, `GradientMaterial` |
| [component.md](./component.md) | `BuildContext`, `Component`, `ShapeComponent`, `FunctionComponent`, `ImportedRegionComponent`, `StampComponent`, `COMPONENT_REGISTRY` |

## Audience Reading Paths

**[Developer]** Start with [types.md](./types.md) to understand the shared vocabulary, then read [shape.md](./shape.md) for how geometry is defined, and [component.md](./component.md) to understand how shapes become blocks in a Scene.

**[Architecture]** Read [component.md](./component.md) first (multi-pass model, `BuildContext`, registry pattern) then [shape.md](./shape.md) for the SDF contract that all geometry must satisfy.

**[Operations]** The core layer has no I/O concerns other than `StampComponent` (file loading with mtime cache). See [component.md](./component.md) — `StampComponent` section — for the caching strategy.
