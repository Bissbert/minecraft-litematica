# CSG Operations

> **Diataxis type:** Reference
> **Audience:** [Developer]

**Source:** `litematica/operations/csg.py`

Constructive Solid Geometry (CSG) combines existing shapes using boolean set operations.
All four classes inherit `BaseShape` and can therefore be nested arbitrarily.

The SDF identity rules that make CSG work:

| Operation | SDF rule | Semantic |
|---|---|---|
| Union | `min(a, b)` | inside if inside any child |
| Intersection | `max(a, b)` | inside only if inside all children |
| Difference | `max(base, −subtract)` | inside if inside base and outside subtracted |

---

## TransformedShape

**Registry key:** `transformed` (internal; not exposed in YAML)
**Description:** A shape with applied transformation

### When to use

Re-position, rotate, or scale any shape.  The transform is applied by mapping query
points into the shape's local coordinate system using the cached inverse transform.

### Signature

```python
@dataclass
class TransformedShape(BaseShape):
    shape: BaseShape
    transform: Transform
```

`_inverse: Transform` is cached in `__post_init__` so `np.linalg.inv` is only called
once, not on every SDF query.

**Evidence:** `litematica/operations/csg.py:27-117`

### SDF

```python
def signed_distance(self, point: Vec3) -> float:
    local_point = self._inverse.apply(point)
    return self.shape.signed_distance(local_point)
```

### Vectorized batch

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # Homogeneous coordinates (N, 4) @ inverse_matrix.T -> (N, 4)
    # Drop w column; pass (N, 3) to child's batch method
```

**Evidence:** `litematica/operations/csg.py:62-83`

### Bounding box

All 8 corners of the inner shape's AABB are transformed individually; the new
AABB is the min/max over the 8 results.

**Evidence:** `litematica/operations/csg.py:85-117`

### Convenience functions (`transforms.py`)

The `litematica/operations/transforms.py` module provides thin wrappers:

| Function | Signature | Example |
|---|---|---|
| `translate` | `(shape, x, y, z) -> TransformedShape` | `translate(sphere, 10, 0, 5)` |
| `rotate_x` | `(shape, angle_deg) -> TransformedShape` | `rotate_x(torus, 90)` |
| `rotate_y` | `(shape, angle_deg) -> TransformedShape` | `rotate_y(cone, 45)` |
| `rotate_z` | `(shape, angle_deg) -> TransformedShape` | `rotate_z(box, 30)` |
| `scale` | `(shape, factor) -> TransformedShape` | `scale(sphere, 2.0)` |
| `transform` | `(shape, xform) -> TransformedShape` | arbitrary `Transform` |

**Evidence:** `litematica/operations/transforms.py:13-124`

### Voxelize example

```python
from litematica.shapes import Cylinder
from litematica.operations import translate, rotate_x
from litematica.core.types import BlockState

# Horizontal cylinder rotated onto its side
horizontal = rotate_x(Cylinder(radius=3.0, height=20.0), 90)
# Then moved up 5 blocks
elevated = translate(horizontal, 0, 5, 0)

block = BlockState("minecraft:oak_log")
blocks = {pos: block for pos in elevated.voxelize(shell_thickness=1.0)}
print(f"Elevated horizontal cylinder: {len(blocks)} blocks")
```

---

## Union

**Registry key:** `union`
**Description:** Union (combination) of multiple shapes

### When to use

Assemble complex structures from multiple simpler shapes — the most frequently
used operator.

### Signature

```python
@dataclass
class Union(BaseShape):
    shapes: List[BaseShape]  # at least one
```

### SDF

```python
def signed_distance(self, point: Vec3) -> float:
    return min(s.signed_distance(point) for s in self.shapes)
```

**Evidence:** `litematica/operations/csg.py:143-149`

### Vectorized batch — AABB pruning

The batch implementation avoids evaluating every child shape for every point by
pruning on the per-child AABB:

```mermaid
sequenceDiagram
  participant V as Voxelizer
  participant U as Union.signed_distance_batch
  participant C as Child shape i

  V->>U: points (N, 3)
  Note over U: result = full(N, +inf)

  loop for each child shape i
    U->>U: (bb_min, bb_max) = shape_i.bounding_box()
    U->>U: lo = bb_min - 2,  hi = bb_max + 2
    U->>U: mask = all(points >= lo) & all(points <= hi)
    alt np.any(mask)
      U->>C: signed_distance_batch(points[mask])
      C-->>U: child_dists (M,)
      U->>U: result[mask] = minimum(result[mask], child_dists)
    else
      U->>U: skip — no points in child AABB
    end
  end

  U-->>V: result (N,)
```

**Caption:** `Union.signed_distance_batch` masks the full point set against each child's padded
AABB before calling the child.  Points outside all children remain at `+inf`.
**Evidence:** `litematica/operations/csg.py:151-183`

### AABB pruning details

- Pad is **2 blocks** on every side, matching the 2-block pad in `BaseShape.voxelize`
  (`litematica/core/shape.py:195`).
- Points outside every child AABB keep `+inf`, which means "outside" — correct
  because if a point is outside all children's bounding boxes it is certainly outside
  the union.
- Points in exactly one child's AABB receive only that child's distance, avoiding
  redundant evaluations.

### Bounding box

Axis-aligned union of all child bounding boxes.

**Evidence:** `litematica/operations/csg.py:185-196`

### Voxelize example

```python
from litematica.shapes import Box, Cylinder, Sphere
from litematica.operations import Union, translate
from litematica.core.types import BlockState

body   = Box(width=8.0, height=6.0, depth=8.0)
tower  = translate(Cylinder(radius=2.0, height=12.0), 3, 3, 3)
roof   = translate(Sphere(radius=3.0), 3, 9, 3)

composite = Union(shapes=[body, tower, roof])
stone = BlockState("minecraft:stone")

blocks = {pos: stone for pos in composite.voxelize(shell_thickness=1.0)}
print(f"Composite: {len(blocks)} blocks")
```

---

## Intersection

**Registry key:** `intersection`
**Description:** Intersection of multiple shapes

### When to use

Carve a shape to the overlap region of two primitives — for instance, cutting a
sphere to the volume inside a box to create a rounded box face.

### Signature

```python
@dataclass
class Intersection(BaseShape):
    shapes: List[BaseShape]  # at least one
```

### SDF

```python
def signed_distance(self, point: Vec3) -> float:
    return max(s.signed_distance(point) for s in self.shapes)
```

**Evidence:** `litematica/operations/csg.py:222-228`

### Vectorized batch

When child AABBs are disjoint the result is immediately `+inf` for all points
(early exit via `bounding_box()` sentinel check).  Otherwise it reduces over all
children with `np.maximum`.

**Evidence:** `litematica/operations/csg.py:230-257`

### Bounding box

The intersection AABB is the **overlap** of all child boxes:
`min_i = max(child_mins)`, `max_i = min(child_maxs)`.
Returns sentinel `((0,0,0),(0,0,0))` when children are disjoint.

**Evidence:** `litematica/operations/csg.py:259-277`

### Voxelize example

```python
from litematica.shapes import Sphere, Box
from litematica.operations import Intersection
from litematica.core.types import BlockState

# Sphere clipped to a box: rounded cuboid
clipped = Intersection(shapes=[Sphere(radius=8.0), Box(width=12.0, height=12.0, depth=12.0)])
block = BlockState("minecraft:quartz_block")

blocks = {pos: block for pos in clipped.voxelize(shell_thickness=0)}
print(f"Rounded box: {len(blocks)} blocks")
```

---

## Difference

**Registry key:** `difference`
**Description:** Subtract shapes from a base shape

### When to use

Cut holes, tunnels, archways, or recesses.  The result is the volume inside `base`
minus the volume inside any shape in `subtract`.

### Signature

```python
@dataclass
class Difference(BaseShape):
    base: BaseShape
    subtract: List[BaseShape]  # at least one
```

### SDF

```python
def signed_distance(self, point: Vec3) -> float:
    result = self.base.signed_distance(point)
    for s in self.subtract:
        result = max(result, -s.signed_distance(point))
    return result
```

Negating the subtracted SDF inverts inside/outside for that child.  `max` then
keeps the point outside if it is inside any subtracted shape.

**Evidence:** `litematica/operations/csg.py:305-317`

### Vectorized batch

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    result = self.base.signed_distance_batch(points)
    for s in self.subtract:
        result = np.maximum(result, -s.signed_distance_batch(points))
    return result
```

No AABB pruning on `Difference`.  Every subtracted shape evaluates the full point set.

**Evidence:** `litematica/operations/csg.py:319-324`

### Bounding box

Same as `base.bounding_box()` — subtraction cannot enlarge the shape.

**Evidence:** `litematica/operations/csg.py:326-333`

### Voxelize example

```python
from litematica.shapes import Box, Cylinder
from litematica.operations import Difference, translate
from litematica.core.types import BlockState

wall   = Box(width=20.0, height=8.0, depth=2.0)
arch   = translate(Cylinder(radius=2.5, height=3.0), 0, -1, 0)  # centered in wall
# Note: rotate_x would be needed for a proper arch; simplified example here
doorway = Difference(base=wall, subtract=[arch])

stone = BlockState("minecraft:stone_bricks")
blocks = {pos: stone for pos in doorway.voxelize(shell_thickness=1.0)}
print(f"Wall with hole: {len(blocks)} blocks")
```

---

## Navigation

- [Operations index](index.md)
- [Array operators](array.md)
- [Scatter utilities](scatter.md)
- [Shapes index](../shapes/index.md)
