# Litematica Framework — API Reference

In-depth reference for every public API in the framework. Pages are grouped by
layer; each leaf page is self-contained with signatures, examples, source
citations (`module.py:line`), and Mermaid diagrams where they help.

## Layers at a glance

```mermaid
flowchart TB
    subgraph Core["core/"]
        Types[types.py]
        Shape[shape.py]
        Transform[transform.py]
        Material[material.py]
        Component[component.py]
    end

    subgraph Geometry["shapes/ + operations/"]
        Primitives[10 vectorized primitives]
        Exotic[4 exotic shapes]
        Sweep[sweep / loft / path]
        Heightmap[heightmap]
        CSG[csg: union/intersection/difference]
        Array[array / mirror / grid]
        Scatter[scatter helpers]
    end

    subgraph Compose["scene/ + materials/ + templates/"]
        Scene[scene.py]
        Serialization[yaml / json round-trip]
        Smart[layered / slope-aware / seam]
        Templates[TemplateBuilder + farms]
    end

    subgraph IO["export/ + import_/ + cli/"]
        Export[export_scene]
        Import[load_litematic]
        CLI[CLI subcommands]
    end

    subgraph Tools["preview/ + analysis/"]
        Preview[render_top_down / iso]
        Lighting[BFS light propagation]
    end

    Core --> Geometry
    Core --> Compose
    Geometry --> Compose
    Compose --> IO
    Compose --> Tools
```

## Reference index

### Core layer
- [Overview](core/index.md)
- [`types.py` — BlockState, Vec3, AIR](core/types.md)
- [`shape.py` — BaseShape contract & vectorization](core/shape.md)
- [`transform.py` — Transform with cached inverse](core/transform.md)
- [`material.py` — Material protocol & built-ins](core/material.md)
- [`component.py` — BuildContext, Component, Stamp & Imported regions](core/component.md)

### Shapes
- [Overview & registry](shapes/index.md)
- [Primitives — Box, Sphere, Cylinder, Ellipsoid, Cone, Capsule, Torus, Pyramid, Plane, Dome](shapes/primitives.md)
- [Exotic — Helix, CrystalCluster, CurvedRoof, CrenellatedCylinder](shapes/exotic.md)
- [Sweep — Path, Sweep, Loft](shapes/sweep.md)
- [Heightmap — `HeightmapShape.from_png`](shapes/heightmap.md)

### Operations
- [Overview](operations/index.md)
- [CSG — Union, Intersection, Difference, TransformedShape](operations/csg.md)
- [Array — LinearArray, RadialArray, Mirror, GridPattern](operations/array.md)
- [Scatter — Poisson disk, weighted noise](operations/scatter.md)

### Materials
- [Overview & Material protocol](materials/index.md)
- [Presets — built-in palette catalogue](materials/presets.md)
- [Smart materials — LayeredMaterial, SlopeAwareMaterial, SeamComponent](materials/smart.md)

### Scene
- [Overview & multi-pass model](scene/index.md)
- [`Scene` — components, voxelize, cache](scene/scene.md)
- [Serialization — YAML / JSON round-trip and the component registry](scene/serialization.md)

### Templates
- [TemplateBuilder contract](templates/index.md)
- [Farms — CactusFarm, LayerStack DSL](templates/farms.md)
- [Cactus components — the 10 building blocks](templates/cactus_components.md)

### Import / Export
- [Export — `export_scene`, single & multi-region](io/export.md)
- [Import — `load_litematic`, stamp cache](io/import.md)

### CLI
- [Overview](cli/index.md)
- [Subcommands — `<shape>`, `scene`, `presets`, `info`, `list`, `new`, `preview`](cli/subcommands.md)

### Preview & analysis
- [Preview rendering — top-down & iso](preview/index.md)
- [Lighting analysis — BFS propagation & spawn-spot detection](analysis/lighting.md)

## Conventions used in these docs

- **Source citations** use the form `litematica/core/shape.py:142` so you can
  jump directly to the definition.
- **Code examples** are runnable; imports match what the framework actually
  exposes today.
- **Mermaid diagrams** are embedded inline; any renderer that supports CommonMark
  + Mermaid (GitHub, GitLab, MkDocs Material, VS Code preview) will display them.
- Vectorized methods (`signed_distance_batch`, `surface_normal_batch`) are
  always marked; if a shape lacks an override it falls back to a scalar loop.

## Where to start

- Building a structure from scratch → [Scene overview](scene/index.md) →
  [shapes/primitives.md](shapes/primitives.md) →
  [materials/presets.md](materials/presets.md)
- Reading or stamping existing schematics →
  [io/import.md](io/import.md) → [core/component.md](core/component.md)
  (`StampComponent`)
- Writing a new template builder →
  [templates/index.md](templates/index.md) →
  [templates/farms.md](templates/farms.md) (`LayerStack` example)
- Performance tuning → [shapes/index.md](shapes/index.md) →
  [operations/csg.md](operations/csg.md) (Union AABB pruning)
