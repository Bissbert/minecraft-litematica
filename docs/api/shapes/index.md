# Shapes API — Index

> **Diataxis type:** Reference
> **Audience:** [Developer]

This page is the top-level reference for every shape class in `litematica/shapes/`.
All shapes are registered in `SHAPE_REGISTRY` (`litematica/shapes/__init__.py:26-45`) and share the
`BaseShape` contract described in `litematica/core/shape.py`.

---

## Class Hierarchy

The diagram below maps inheritance.  `BaseShape` is abstract; every concrete class must implement
`signed_distance` and `bounding_box`.  The CSG/array operators live in `litematica/operations/`
but inherit `BaseShape` and are therefore composable with any shape.

```mermaid
flowchart TB
  subgraph Core["litematica/core/"]
    BS["BaseShape\n(abstract)"]
  end

  subgraph Primitives["litematica/shapes/ — vectorized primitives"]
    Box["Box"]
    Sphere["Sphere"]
    Cylinder["Cylinder"]
    Ellipsoid["Ellipsoid"]
    Cone["Cone"]
    Capsule["Capsule"]
    Torus["Torus"]
    Pyramid["Pyramid"]
    Plane["Plane"]
    Dome["Dome"]
  end

  subgraph Exotic["litematica/shapes/ — loop-fallback exotic"]
    Helix["Helix"]
    CrystalCluster["CrystalCluster"]
    CurvedRoof["CurvedRoof"]
    CrenellatedCylinder["CrenellatedCylinder"]
  end

  subgraph Sweep_Heightmap["litematica/shapes/ — path / terrain"]
    Path["Path\n(not a BaseShape)"]
    Sweep["Sweep"]
    Loft["Loft"]
    HM["HeightmapShape"]
  end

  BS --> Box
  BS --> Sphere
  BS --> Cylinder
  BS --> Ellipsoid
  BS --> Cone
  BS --> Capsule
  BS --> Torus
  BS --> Pyramid
  BS --> Plane
  BS --> Dome
  BS --> Helix
  BS --> CrystalCluster
  BS --> CurvedRoof
  BS --> CrenellatedCylinder
  BS --> Sweep
  BS --> Loft
  BS --> HM

  Path -->|consumed by| Sweep
  Path -->|consumed by| Loft
```

**Caption:** Full inheritance tree.  Every leaf class is directly usable in a `Scene` element or
as a child of a CSG operator.
**Evidence:** `litematica/shapes/__init__.py:7-23`, `litematica/core/shape.py:47-109`

---

## Shape Registry Table

The `SHAPE_REGISTRY` dict maps string keys to classes for CLI generation and YAML
deserialization (`litematica/shapes/__init__.py:26-45`).

| Registry Key | Class | Parameters | Bounding-Box Rule | `signed_distance_batch`? |
|---|---|---|---|---|
| `box` | `Box` | `width`, `height`, `depth` | `(±w/2, ±h/2, ±d/2)` | Yes — vectorized |
| `sphere` | `Sphere` | `radius` | `(±r, ±r, ±r)` | Yes — vectorized |
| `cylinder` | `Cylinder` | `radius`, `height` | `(±r, ±h/2, ±r)` | Yes — vectorized |
| `ellipsoid` | `Ellipsoid` | `radius_x`, `radius_y`, `radius_z` | `(±rx, ±ry, ±rz)` | Yes — vectorized |
| `cone` | `Cone` | `radius`, `height` | same as Cylinder | Yes — vectorized |
| `capsule` | `Capsule` | `radius`, `height` | `(±r, -(h/2+r), ±r)` to `(±r, h/2+r, ±r)` | Yes — vectorized |
| `torus` | `Torus` | `major_radius`, `minor_radius` | `(±(R+r), ±r, ±(R+r))` | Yes — vectorized |
| `pyramid` | `Pyramid` | `base_width`, `base_depth`, `height` | `(±bw/2, ±h/2, ±bd/2)` | Yes — vectorized |
| `plane` | `Plane` | `normal_x`, `normal_y`, `normal_z`, `distance` | `±1000` sentinel | Yes — vectorized |
| `dome` | `Dome` | `radius`, `height` | `(±r, 0, ±r)` to `(±r, h, ±r)` | Yes — vectorized |
| `helix` | `Helix` | `radius`, `height`, `turns`, `thickness` | `(±(r+t), 0, ±(r+t))` to height | No — scalar loop |
| `crystal_cluster` | `CrystalCluster` | `base_radius`, `cluster_height`, `num_crystals`, `crystal_variance`, `seed` | `1.5×base_radius` conservative | No — delegates to Union |
| `curved_roof` | `CurvedRoof` | `base_width`, `base_depth`, `height`, `curvature`, `corner_upturn` | includes max upturn | No — scalar loop |
| `crenellated_cylinder` | `CrenellatedCylinder` | `radius`, `height`, `merlon_count`, `merlon_height`, `merlon_width`, `merlon_depth` | `radius + merlon_depth` | No — delegates to Union |
| `sweep` | `Sweep` | `profile`, `path`, `twist` — YAML only | path AABB + profile radius | No — scalar segment loop |
| `loft` | `Loft` | `profiles`, `path` — YAML only | path AABB + max profile radius | No — scalar segment loop |
| `heightmap` | `HeightmapShape` | `heights`, `width`, `depth`, `height_scale` | `(0,0,0)` to `(width, max_h, depth)` | Yes — vectorized |

---

## BaseShape Contract

**Evidence:** `litematica/core/shape.py:47-242`

Every shape class must implement two abstract methods:

```python
def signed_distance(self, point: Vec3) -> float: ...
def bounding_box(self) -> BoundingBox: ...
```

The base class provides these concrete methods for free:

| Method | Signature | Notes |
|---|---|---|
| `signed_distance_batch` | `(points: np.ndarray) -> np.ndarray` | Default loops; override for performance |
| `voxelize` | `(shell_thickness: float = 0.0) -> Iterator[Vec3Int]` | Builds meshgrid, calls `signed_distance_batch` once |
| `contains` | `(point: Vec3) -> bool` | Returns `signed_distance(point) <= 0` |
| `surface_normal` | `(point: Vec3, eps: float = 0.5) -> Vec3` | Six-sample central differences |
| `surface_normal_batch` | `(points: np.ndarray, eps: float = 0.5) -> np.ndarray` | Vectorized normals |
| `get_blocks` | `(shell_thickness: float = 2.0) -> List[Vec3Int]` | Convenience wrapper for `voxelize` |

### Voxelization details

`voxelize` pads the bounding box by 2 blocks on each side, builds a full meshgrid, evaluates
`signed_distance_batch` once, and applies the following mask:

- **Solid mode** (`shell_thickness == 0`): `dist <= 0.5`
- **Shell mode** (`shell_thickness > 0`): `|dist| <= shell_thickness/2 + 0.3`

`litematica/core/shape.py:178-229`

---

## Navigation

- [Primitives](primitives.md) — Box, Sphere, Cylinder, Ellipsoid, Cone, Capsule, Torus, Pyramid, Plane, Dome
- [Exotic shapes](exotic.md) — Helix, CrystalCluster, CurvedRoof, CrenellatedCylinder
- [Sweep / Loft / Path](sweep.md) — path-based swept shapes
- [HeightmapShape](heightmap.md) — terrain surfaces from 2-D grids
- [Operations index](../operations/index.md) — CSG, array, scatter
