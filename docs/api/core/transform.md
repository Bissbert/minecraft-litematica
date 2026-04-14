# `litematica/core/transform.py` — 3D Transforms

> **Diataxis type:** Reference

## Overview

`transform.py` provides a single class, `Transform`, that represents any affine 3D transformation as a 4×4 homogeneous matrix. The class is designed to be used in a **right-to-left composition style**: `a.then(b)` means "first apply `a`, then apply `b`", producing a new `Transform` whose matrix is `b.matrix @ a.matrix`.

All factory class-methods (`translation`, `rotation_x`, `rotation_y`, `rotation_z`, `scale`, `from_rotation_xyz`) return fresh `Transform` instances, so the object is effectively immutable in practice — the only mutable state is the `matrix` field itself, which callers should treat as read-only after construction.

The **cached inverse** is computed once in `__post_init__` (`litematica/core/transform.py:53`) and stored as `_inverse_matrix`. Because voxelization calls `apply_inverse` once per candidate block position — potentially millions of times for large shapes — this cache is a significant performance feature. A `TransformedShape` passes every world-space voxel candidate through `apply_inverse` to bring it into the shape's local coordinate system before evaluating the SDF.

Source file: `litematica/core/transform.py`

---

## Class Diagram

```mermaid
classDiagram
    class Transform {
        +matrix: ndarray  (4x4 float64)
        -_inverse_matrix: ndarray  (cached)
        +identity() Transform
        +translation(x, y, z) Transform
        +rotation_x(angle_deg) Transform
        +rotation_y(angle_deg) Transform
        +rotation_z(angle_deg) Transform
        +scale(sx, sy, sz) Transform
        +from_rotation_xyz(x_deg, y_deg, z_deg) Transform
        +then(other) Transform
        +inverse() Transform
        +is_identity(tol) bool
        +apply(point) Vec3
        +apply_inverse(point) Vec3
        +to_dict() dict
        +from_dict(data) Transform
    }
```

Evidence: `litematica/core/transform.py:27–205`

---

## Class: `Transform`

**Source:** `litematica/core/transform.py:27–205`

A dataclass wrapping a `numpy.ndarray` of shape `(4, 4)`. The homogeneous fourth row is always `[0, 0, 0, 1]` for the affine transforms produced by the factory methods.

### Field

```python
matrix: np.ndarray = field(default_factory=lambda: np.eye(4, dtype=np.float64))
```

Defaults to the identity matrix. The `__post_init__` method validates the shape and caches the inverse (`litematica/core/transform.py:46–53`).

---

### Factory class-methods

#### `Transform.identity() -> Transform`

```python
t = Transform.identity()
```

Returns the identity transform — no translation, no rotation, scale factor 1. `is_identity()` returns `True` for this instance. (`litematica/core/transform.py:56–58`)

#### `Transform.translation(x, y, z) -> Transform`

```python
t = Transform.translation(10.0, 0.0, -5.0)
```

Produces a pure translation matrix with the given offsets in the fourth column. (`litematica/core/transform.py:60–67`)

#### `Transform.rotation_x(angle_deg) -> Transform`

```python
t = Transform.rotation_x(45.0)
```

Right-hand rotation around the X axis by `angle_deg` degrees. The underlying matrix follows the standard convention: positive angles rotate +Y toward +Z. (`litematica/core/transform.py:69–79`)

#### `Transform.rotation_y(angle_deg) -> Transform`

```python
t = Transform.rotation_y(90.0)
```

Rotation around the Y (vertical) axis. Positive angles rotate +X toward -Z (clockwise when viewed from above in Minecraft's coordinate system). (`litematica/core/transform.py:81–91`)

#### `Transform.rotation_z(angle_deg) -> Transform`

```python
t = Transform.rotation_z(30.0)
```

Rotation around the Z axis. (`litematica/core/transform.py:93–103`)

#### `Transform.scale(sx, sy=None, sz=None) -> Transform`

```python
# Uniform scale
t = Transform.scale(2.0)          # sx=sy=sz=2

# Non-uniform scale (use with caution — corrupts SDF semantics)
t = Transform.scale(2.0, 1.0, 3.0)
```

When only `sx` is provided, `sy` and `sz` default to `sx` (uniform scaling). Non-uniform scaling corrupts the Euclidean distance invariant that SDFs rely on; prefer uniform scaling when wrapping shapes for CSG. (`litematica/core/transform.py:105–123`)

#### `Transform.from_rotation_xyz(x_deg, y_deg, z_deg) -> Transform`

```python
t = Transform.from_rotation_xyz(0.0, 45.0, 0.0)
```

Convenience combinator: equivalent to `rotation_x(x_deg).then(rotation_y(y_deg)).then(rotation_z(z_deg))`. The application order is X first, then Y, then Z. (`litematica/core/transform.py:125–132`)

---

### Instance methods

#### `then(other: Transform) -> Transform`

```python
t = Transform.rotation_y(90.0).then(Transform.translation(5.0, 0.0, 0.0))
# Rotates first, then translates in world space
```

Composes transforms: `self` is applied first, `other` is applied second. Internally computes `other.matrix @ self.matrix`. Returns a new `Transform`. (`litematica/core/transform.py:134–136`)

#### `inverse() -> Transform`

```python
inv = t.inverse()
original = inv.then(t)
assert original.is_identity()
```

Returns a new `Transform` wrapping the cached `_inverse_matrix`. The inverse is computed once at construction; this method copies it into a fresh `Transform`. (`litematica/core/transform.py:138–140`)

#### `is_identity(tol: float = 1e-9) -> bool`

```python
if transform.is_identity():
    effective_shape = shape  # skip TransformedShape wrapper
```

Returns `True` if the matrix is within `tol` (default `1e-9`) of the 4×4 identity. Used by `ShapeComponent.build` to skip the `TransformedShape` wrapper when no transform has been applied, avoiding unnecessary computation. (`litematica/core/transform.py:142–144`)

#### `apply(point: Vec3) -> Vec3`

```python
world_pos = transform.apply((0.0, 0.0, 0.0))
```

Transforms a point from local to world space. The w=1 homogeneous coordinate is implicit — only the 3×4 upper portion of the matrix is used. (`litematica/core/transform.py:146–154`)

#### `apply_inverse(point: Vec3) -> Vec3`

```python
local_pos = transform.apply_inverse(world_pos)
sdf_value = shape.signed_distance(local_pos)
```

Transforms a point from world to local space using the cached `_inverse_matrix`. This is the hot path during voxelization: every candidate block position in the bounding box is transformed from world space back to the shape's own coordinate system so the SDF can be evaluated correctly. (`litematica/core/transform.py:156–164`)

#### `to_dict() -> dict`

```python
data = transform.to_dict()
# Pure translation → {"translate": [tx, ty, tz]}
# Identity         → {}
# General matrix   → {"matrix": [[...], ...]}
```

Serialises the transform. Emits a human-readable `{"translate": [...]}` form when the matrix is a pure translation; falls back to the raw 4×4 matrix list otherwise. (`litematica/core/transform.py:166–180`)

#### `Transform.from_dict(data: dict) -> Transform`

```python
t = Transform.from_dict({"translate": [10, 0, -5]})
t = Transform.from_dict({"rotate_y": 90, "translate": [0, 5, 0]})
t = Transform.from_dict({"matrix": [[...], ...]})
```

Deserialises from the dictionary format produced by `to_dict()`, and also supports a decomposed form with keys `translate`, `rotate_x`, `rotate_y`, `rotate_z`, and `scale`. Decomposed keys are applied in the order: translate → rotate_x → rotate_y → rotate_z → scale. (`litematica/core/transform.py:182–205`)

---

## Composition Example

```python
from litematica.core.transform import Transform

# Build a transform that: rotates 90° around Y, then moves to world position (32, 64, -16)
t = Transform.rotation_y(90.0).then(Transform.translation(32.0, 64.0, -16.0))

# Apply to a local origin point
world = t.apply((0.0, 0.0, 0.0))
# → (32.0, 64.0, -16.0)

# Apply to a point 5 units along local +Z
world2 = t.apply((0.0, 0.0, 5.0))
# After Y-90 rotation: local Z maps to world -X
# → (32.0 - 5.0, 64.0, -16.0) = (27.0, 64.0, -16.0)

# Round-trip via inverse
local_back = t.apply_inverse(world2)
# → approximately (0.0, 0.0, 5.0)
```

---

## Serialization Round-Trip

```python
from litematica.core.transform import Transform
import json

original = Transform.translation(10.0, 5.0, -3.0)
data = original.to_dict()
# {"translate": [10.0, 5.0, -3.0]}

restored = Transform.from_dict(data)
assert restored.is_identity() == False
assert abs(restored.apply((0, 0, 0))[0] - 10.0) < 1e-9
```

---

## Design Notes

**Cached inverse is load-bearing.** The inverse matrix is computed once in `__post_init__` via `numpy.linalg.inv`. For scenes with many `ShapeComponent` elements, each voxelizing over millions of candidate points, skipping recomputation on every `apply_inverse` call is critical. (`litematica/core/transform.py:53`)

**Non-uniform scale corrupts SDFs.** The module docstring (`litematica/core/transform.py:11–13`) explicitly warns: a non-uniform scale changes distances by a non-constant factor, so `surface_normal` and CSG operations will produce incorrect results. Use `Transform.scale(s)` (uniform) when combining with SDF-based shapes.

**`then` composition order.** The convention `a.then(b)` = "a first, b second" matches standard mathematical notation `b ∘ a` and corresponds to the matrix product `b.matrix @ a.matrix`. This is the opposite of some graphics APIs that use `a * b` to mean "a first". The docstring of `then` makes this explicit (`litematica/core/transform.py:134–135`).

**YAML decomposed format.** `from_dict` supports a human-friendly decomposed form (`translate`, `rotate_y`, `scale`, etc.) so that YAML scene files can define transforms without raw matrix numbers. The application order of decomposed keys is fixed: translate → rotate_x → rotate_y → rotate_z → scale. This order is not currently documented in the dict format itself; callers constructing complex transforms by hand should use `to_dict()` on a known-correct `Transform` to produce the canonical representation.

---

## Cross-references

- [shape.md](./shape.md) — `TransformedShape` in `operations/csg.py` pairs a `BaseShape` with a `Transform`; `apply_inverse` is the bridge between world-space voxels and shape-local SDF evaluation
- [component.md](./component.md) — `ShapeComponent` holds a `Transform` field; `is_identity()` guards the `TransformedShape` creation
