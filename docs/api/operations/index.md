# Operations API — Index

> **Diataxis type:** Reference
> **Audience:** [Developer]

The `litematica/operations/` package contains everything that *combines*, *transforms*,
or *spatially repeats* shapes without defining new geometry from scratch.

---

## Package Contents

| Module | Classes / Functions | Purpose |
|---|---|---|
| `csg.py` | `Union`, `Intersection`, `Difference`, `TransformedShape` | Boolean geometry and world-space positioning |
| `transforms.py` | `translate`, `rotate_x`, `rotate_y`, `rotate_z`, `scale`, `transform` | Convenience wrappers that create `TransformedShape` |
| `array.py` | `LinearArray`, `RadialArray`, `Mirror`, `GridPattern` | Spatial repetition of a child shape |
| `scatter.py` | `poisson_disk_2d`, `weighted_noise_3d` | Procedural point placement (not shapes) |

**Evidence:** `litematica/operations/__init__.py:1-53`

---

## Class Hierarchy

All four CSG/array classes inherit `BaseShape` and are therefore first-class citizens
everywhere a shape is accepted — including as children of other CSG operators.

```mermaid
flowchart TB
  subgraph Core["litematica/core/"]
    BS["BaseShape\n(abstract)"]
  end

  subgraph CSG["litematica/operations/csg.py"]
    TS["TransformedShape"]
    U["Union"]
    I["Intersection"]
    D["Difference"]
  end

  subgraph Array["litematica/operations/array.py"]
    LA["LinearArray"]
    RA["RadialArray"]
    M["Mirror"]
    GP["GridPattern"]
  end

  subgraph Scatter["litematica/operations/scatter.py — functions only"]
    PD["poisson_disk_2d()"]
    WN["weighted_noise_3d()"]
  end

  BS --> TS
  BS --> U
  BS --> I
  BS --> D
  BS --> LA
  BS --> RA
  BS --> M
  BS --> GP
```

**Caption:** All CSG and array operators are `BaseShape` subclasses.  Scatter functions
are standalone utilities, not shapes.
**Evidence:** `litematica/operations/csg.py:27-333`, `litematica/operations/array.py:44-353`

---

## Per-audience reading paths

**Building structures:** Start with [csg.md](csg.md) — `Union` and `Difference` are
the most frequently used operators.

**Repetitive elements** (columns, battlements, torches): [array.md](array.md) —
`LinearArray`, `RadialArray`, `GridPattern`.

**Organic placement** (trees, rocks, vegetation): [scatter.md](scatter.md) —
`poisson_disk_2d` for natural spacing, `weighted_noise_3d` for blob-like scatter.

---

## Navigation

- [CSG operations](csg.md) — Union / Intersection / Difference / TransformedShape
- [Array operators](array.md) — LinearArray / RadialArray / Mirror / GridPattern
- [Scatter utilities](scatter.md) — poisson_disk_2d / weighted_noise_3d
- [Shapes index](../shapes/index.md)
