# Scene Layer — API Reference

> **Diataxis type:** Reference

The `litematica/scene/` package is responsible for composing components into a renderable
scene and for serializing that scene to and from human-readable files. It sits between
the core component model and the export pipeline.

## Module Map

```mermaid
flowchart LR
    subgraph scene["litematica/scene/"]
        SC["scene.py\nScene · SceneElement\nvoxelize · add · save_*\nload_* · compute_bounds"]
        SER["serialization.py\nscene_to_dict · dict_to_scene\nYAML · JSON loaders\n_dict_to_component · _element_to_dict"]
    end

    subgraph core["litematica/core/"]
        COMP["component.py\nComponent · BuildContext\nCOMPONENT_REGISTRY"]
        SHAPE["shape.py\nBaseShape"]
        MAT["material.py\nMaterial"]
    end

    subgraph io["I/O"]
        EXP["export/litematic.py\nexport_scene"]
        IMP["import_/litematic.py\nload_litematic"]
    end

    SC --> COMP
    SC --> SHAPE
    SC --> MAT
    SC --> SER
    SC --> EXP
    SER --> COMP
    SER --> SHAPE
    SER --> MAT
```

_Scene is the only layer that reaches into both the core component model and the I/O
layer. It never imports from `templates/` — the dependency runs the other direction._

**Evidence:** `litematica/scene/scene.py:16-25`, `litematica/scene/serialization.py:25-34`

## The Multi-Pass Voxelization Model

`Scene.voxelize()` drives a multi-pass build loop. The design separates structural
placement from connection-aware updates (e.g. glass-pane connection flags that depend
on what is placed in adjacent cells).

**Pass index convention** (`litematica/core/component.py:9-15`):

| Pass | Purpose |
|---|---|
| 0 | Structural placement — walls, floors, shaped geometry, hoppers, signs |
| 1 | Connection-aware recomputation — glass-pane connections, wall-torch facing |
| 2+ | Reserved for future use |

All components share a single `BuildContext` instance across every pass. A component
registered for pass 1 can read (via `ctx.get`) what a pass-0 component wrote.

Within a pass, components execute in the order they were appended to
`scene.components`. Later writes unconditionally overwrite earlier ones
(`litematica/core/component.py:155-157`).

The cache (`_voxel_cache`) holds the final `Dict[Vec3Int, BlockState]` and is
invalidated whenever `add_component` is called (`litematica/scene/scene.py:91-93`).
Re-calling `voxelize()` on an unchanged scene costs nothing after the first run.

## Pages in This Section

| Page | Contents |
|---|---|
| [scene.md](./scene.md) | `Scene` class — full API, cache lifecycle, I/O delegates |
| [serialization.md](./serialization.md) | YAML/JSON round-trip, `COMPONENT_REGISTRY` integration, what gets dropped |

## Audience Reading Paths

**[Developer]** Start here to understand the pass model, then read
[scene.md](./scene.md) for the full `Scene` API and [serialization.md](./serialization.md)
if you need to persist or version-control scene definitions.

**[Architecture]** The multi-pass model is the key extensibility point: a new
`Component` subclass opts into a specific pass without touching existing components.
Read the component registry pattern in [serialization.md](./serialization.md) to see
how new component types survive a YAML round-trip.

**[Operations]** Voxelization is the only CPU-bound step. A scene of ~10 000 blocks
typically takes under 1 s. The cache means repeated `save_litematic` calls on the
same scene re-use the computed result without re-running shapes.
