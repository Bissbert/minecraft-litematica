# `litematica/core/shape.py` — Shape Abstraction

> **Diataxis type:** Reference

## Overview

`shape.py` defines the geometric contract that every shape in the framework must satisfy. The design centres on the **Signed Distance Function (SDF)**: a scalar function `f(point) → float` where a negative return value means the point is inside the shape, zero means it is on the surface, and positive means it is outside.

All thirteen shape primitives (Box, Sphere, Cylinder, Torus, etc.) and all CSG combinators (Union, Intersection, Difference) implement this contract by subclassing `BaseShape`. The base class then builds the entire voxelization pipeline on top of the two abstract methods, so concrete shapes only need to solve a pure mathematics problem — they never deal with Minecraft coordinates, block iteration, or mesh generation.

The `ShapeParameter` dataclass provides introspection metadata for each shape's configurable parameters, enabling CLI auto-generation and YAML scene loading without requiring separate schema files.

Source file: `litematica/core/shape.py`

---

## Class Diagram

```mermaid
classDiagram
    class BaseShape {
        <<abstract>>
        +shape_name: str
        +shape_description: str
        +parameters: List[ShapeParameter]
        +signed_distance(point: Vec3) float*
        +bounding_box() BoundingBox*
        +signed_distance_batch(points: ndarray) ndarray
        +surface_normal(point: Vec3, eps: float) Vec3
        +surface_normal_batch(points: ndarray, eps: float) ndarray
        +contains(point: Vec3) bool
        +voxelize(shell_thickness: float) Iterator~Vec3Int~
        +get_blocks(shell_thickness: float) List~Vec3Int~
    }

    class ShapeParameter {
        +name: str
        +param_type: type
        +description: str
        +default: Any
        +min_value: float
        +max_value: float
        +required: bool
    }

    BaseShape ..> ShapeParameter : declares via parameters[]
```

_`BaseShape` is the single extension point. Subclasses provide `signed_distance` and `bounding_box`; all other methods are inherited for free._

Evidence: `litematica/core/shape.py:47–241`

---

## Class: `ShapeParameter`

**Source:** `litematica/core/shape.py:22–45`

A dataclass holding introspection metadata for one configurable parameter of a shape. Concrete shapes declare a list of these as the class variable `parameters`.

### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `name` | `str` | required | Parameter name; used as the CLI argument name |
| `param_type` | `type` | required | Python type (`float`, `int`, `str`) |
| `description` | `str` | required | Human-readable help text |
| `default` | `Any` | `None` | Default value; `None` means the parameter is required |
| `min_value` | `float \| None` | `None` | Minimum allowed value for validation |
| `max_value` | `float \| None` | `None` | Maximum allowed value for validation |

### Property: `required`

```python
@property
def required(self) -> bool:
    return self.default is None
```

Returns `True` when no default is provided. (`litematica/core/shape.py:42–44`)

### Usage example

```python
from litematica.core.shape import ShapeParameter

radius_param = ShapeParameter(
    name="radius",
    param_type=float,
    description="Sphere radius in blocks",
    default=5.0,
    min_value=0.5,
    max_value=64.0,
)
print(radius_param.required)  # False — has a default
```

---

## Class: `BaseShape`

**Source:** `litematica/core/shape.py:47–241`

Abstract base class implementing the full voxelization pipeline on top of two abstract methods.

### Class variables

```python
shape_name: ClassVar[str] = "base"
shape_description: ClassVar[str] = "Base shape class"
parameters: ClassVar[List[ShapeParameter]] = []
```

Subclasses override these three class variables to expose themselves to CLI and YAML loaders.

---

### Abstract method: `signed_distance`

```python
@abstractmethod
def signed_distance(self, point: Vec3) -> float: ...
```

**Source:** `litematica/core/shape.py:73–84`

The fundamental SDF query. Returns a float where:

- `< 0` — point is **inside** the shape
- `= 0` — point is **on** the surface
- `> 0` — point is **outside** the shape

Subclasses must make this Euclidean-distance-correct for the `surface_normal` approximation and CSG composition to work correctly. A non-uniform `Transform.scale` will corrupt this invariant (see [transform.md](./transform.md) — Design Notes).

---

### Abstract method: `bounding_box`

```python
@abstractmethod
def bounding_box(self) -> BoundingBox: ...
```

**Source:** `litematica/core/shape.py:86–94`

Returns an axis-aligned bounding box `((min_x, min_y, min_z), (max_x, max_y, max_z))` that fully encloses the shape. This is used by `voxelize` to build the candidate block meshgrid. Overly conservative boxes are acceptable; tight boxes improve performance.

---

### Method: `signed_distance_batch`

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray: ...
```

**Source:** `litematica/core/shape.py:96–109`

Evaluates the SDF on an `(N, 3)` float64 array of points, returning an `(N,)` float64 array of distances.

The default implementation loops over `signed_distance` — correct but O(N) Python overhead. Subclasses should **override this method with a vectorised NumPy formula** to achieve the performance gains that make large shapes tractable. The `voxelize` method calls `signed_distance_batch` exactly once per voxelization, making it the single most impactful performance target for shape implementors.

```python
# Example: how a vectorised subclass overrides the batch method
import numpy as np
from litematica.core.shape import BaseShape
from litematica.core.types import Vec3, BoundingBox

class Sphere(BaseShape):
    shape_name = "sphere"
    shape_description = "A sphere"

    def __init__(self, radius: float) -> None:
        self.radius = radius

    def signed_distance(self, point: Vec3) -> float:
        x, y, z = point
        return (x*x + y*y + z*z) ** 0.5 - self.radius

    def bounding_box(self) -> BoundingBox:
        r = self.radius
        return ((-r, -r, -r), (r, r, r))

    # Vectorised override — avoids Python loop
    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        lengths = np.linalg.norm(points, axis=1)
        return lengths - self.radius
```

---

### Method: `surface_normal`

```python
def surface_normal(self, point: Vec3, eps: float = 0.5) -> Vec3: ...
```

**Source:** `litematica/core/shape.py:111–133`

Approximates the outward unit surface normal at `point` using central differences. Six SDF evaluations are made (one per ±axis offset by `eps`) and the resulting gradient vector is normalised.

`eps=0.5` is the default because it matches the half-voxel resolution of Minecraft's block grid, avoiding numerical noise at voxel boundaries. For analytic shapes it is safe to use a smaller value.

```python
from litematica.core.shape import BaseShape
# (using the Sphere from the example above)
sphere = Sphere(radius=5.0)
normal = sphere.surface_normal((5.0, 0.0, 0.0))
# Approximately (1.0, 0.0, 0.0) — points outward along +X
```

---

### Method: `surface_normal_batch`

```python
def surface_normal_batch(self, points: np.ndarray, eps: float = 0.5) -> np.ndarray: ...
```

**Source:** `litematica/core/shape.py:135–164`

Vectorised version of `surface_normal`. Calls `signed_distance_batch` six times (two per axis), stacks results into an `(N, 3)` array, and row-normalises. Divide-by-zero is guarded by clamping the row length to 1.0 where it would fall below `1e-9`. (`litematica/core/shape.py:163`)

This method is called by `ShapeComponent.build` when `pass_normals=True` to populate `BuildContext.normals`.

---

### Method: `contains`

```python
def contains(self, point: Vec3) -> bool: ...
```

**Source:** `litematica/core/shape.py:166–176`

Returns `True` if `signed_distance(point) <= 0`. This is the scalar inside-test used in simple logical checks; the batch path through `voxelize` is preferred for performance.

---

### Method: `voxelize`

```python
def voxelize(self, shell_thickness: float = 0.0) -> Iterator[Vec3Int]: ...
```

**Source:** `litematica/core/shape.py:178–229`

The core rasterisation method. It:

1. Calls `bounding_box()` and expands it by a 2-block pad.
2. Builds a NumPy meshgrid over the padded integer range.
3. Flattens the meshgrid to an `(N, 3)` point array.
4. Calls `signed_distance_batch` once to obtain all distances.
5. Applies a mask:
   - **Solid** (`shell_thickness == 0`): keeps points where `dist <= 0.5`
   - **Shell** (`shell_thickness > 0`): keeps points where `|dist| <= shell_thickness/2 + 0.3`
6. Yields surviving integer `(x, y, z)` tuples.

The 0.3 "fudge" on shell mode and the 0.5 threshold on solid mode are intentional: they compensate for the discrete grid snapping that makes the exact zero-crossing boundary under-inclusive.

```python
from litematica.core.shape import BaseShape
# (using the Sphere from the example above)
sphere = Sphere(radius=3.0)

solid_blocks = list(sphere.voxelize(shell_thickness=0))
shell_blocks = list(sphere.voxelize(shell_thickness=2.0))
print(f"Solid: {len(solid_blocks)} blocks")
print(f"Shell (2-block wall): {len(shell_blocks)} blocks")
```

---

### Method: `get_blocks`

```python
def get_blocks(self, shell_thickness: float = 2.0) -> List[Vec3Int]: ...
```

**Source:** `litematica/core/shape.py:231–241`

Convenience wrapper that materialises the `voxelize` iterator into a list. Note that the **default `shell_thickness` here is `2.0`**, not `0.0` as in `voxelize`. This reflects the common use case of a hollow structure.

```python
sphere = Sphere(radius=5.0)
blocks = sphere.get_blocks()          # hollow shell, thickness=2
solid  = sphere.get_blocks(shell_thickness=0)  # solid sphere
```

---

## Voxelization Pipeline — Sequence Diagram

```mermaid
sequenceDiagram
    participant SC as ShapeComponent
    participant TS as TransformedShape / BaseShape
    participant BB as bounding_box()
    participant SDB as signed_distance_batch()
    participant CTX as BuildContext

    SC->>TS: voxelize(shell_thickness)
    TS->>BB: get bounding box
    BB-->>TS: ((min), (max))
    TS->>TS: build meshgrid (N×3 array)
    TS->>SDB: evaluate all N points
    SDB-->>TS: distances (N,)
    TS->>TS: apply shell/solid mask
    TS-->>SC: Iterator[Vec3Int]
    SC->>CTX: set(pos, material.select_block(...))
```

_`signed_distance_batch` is called exactly once per voxelization, making it the primary performance target for shape implementors._

Evidence: `litematica/core/shape.py:192–228`, `litematica/core/component.py:225–240`

---

## Design Notes

**Override `signed_distance_batch` for performance.** The default loops Python-side over `signed_distance`. For shapes with large bounding boxes this will be very slow. All production shapes in `litematica/shapes/` provide vectorised NumPy overrides.

**The 2-block bounding box pad** (`litematica/core/shape.py:195–201`) exists to catch edge blocks whose block-center coordinates fall within the box but whose SDF value just barely crosses zero. Without the pad, surface blocks at the exact max-corner are sometimes missed.

**CSG composability.** Because the SDF contract is mathematically composable — `min(sdf_a, sdf_b)` is Union, `max(sdf_a, sdf_b)` is Intersection — `BaseShape` is a natural extension point for CSG nodes. The `operations/csg.py` module exploits this: `TransformedShape`, `UnionShape`, `IntersectionShape`, and `DifferenceShape` are all `BaseShape` subclasses.

**Non-uniform scale breaks SDFs.** Applying `Transform.scale(2, 1, 3)` to a shape distorts the distance field so that the gradient magnitude is no longer 1 everywhere. `surface_normal` will still produce a direction but it will not be exactly unit-length. This is a known limitation documented in `transform.py`'s module docstring (`litematica/core/transform.py:11–13`).

**Extension point.** To add a new shape primitive: subclass `BaseShape`, implement `signed_distance` and `bounding_box`, override `signed_distance_batch` with a NumPy formula, set the `shape_name` / `shape_description` / `parameters` class variables, and register in `litematica/shapes/__init__.py`.

---

## Cross-references

- [types.md](./types.md) — `Vec3`, `Vec3Int`, `BoundingBox`
- [transform.md](./transform.md) — `TransformedShape` (in `operations/csg.py`) wraps a `BaseShape` + `Transform`
- [component.md](./component.md) — `ShapeComponent.build` drives `voxelize` and `surface_normal_batch`
