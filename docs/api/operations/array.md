# Array Operators

> **Diataxis type:** Reference
> **Audience:** [Developer]

**Source:** `litematica/operations/array.py`

Array operators repeat a child shape spatially without materializing intermediate copies.
They are `BaseShape` subclasses that evaluate the child SDF at each implied replica
position and return the minimum — semantically equivalent to a `Union` of translated or
rotated copies, but without constructing the intermediate list.

All four operators are **YAML-only** (`parameters = []`) because their arguments cannot
be expressed as scalar CLI values.

---

## LinearArray

**Registry key:** `linear_array`
**Description:** Repeat a shape N times along an offset vector

### When to use

Colonnades, fence posts, row houses, floor tiles along a single axis.
The first copy is at the origin (the child's natural position); subsequent copies
are offset by successive multiples of `offset`.

### Signature

```python
@dataclass
class LinearArray(BaseShape):
    child:  BaseShape
    count:  int   # >= 1
    offset: Vec3  # (dx, dy, dz) applied between successive copies
```

Pre-computed field (not user-set): `_offsets: np.ndarray` of shape `(count, 3)`,
where row `i = i × offset`.

**Evidence:** `litematica/operations/array.py:44-115`

### SDF

```
sdf(p) = min over i in [0, count) of child.sdf(p - i × offset)
```

Scalar implementation loops over `count`; batch implementation loops over `count`
but operates on the full `(N, 3)` point array each iteration.

**Evidence:** `litematica/operations/array.py:79-100`

### Bounding box

Union of the child AABB at offset `0` and the child AABB at offset `(count-1) × offset`:

```
x_vals = [bb.min_x, bb.max_x, bb.min_x + last*dx, bb.max_x + last*dx]
y_vals = analogous
z_vals = analogous
bb = (min(x_vals), min(y_vals), min(z_vals)),
     (max(x_vals), max(y_vals), max(z_vals))
```

**Evidence:** `litematica/operations/array.py:102-115`

### Voxelize example

```python
from litematica.shapes import Cylinder
from litematica.operations.array import LinearArray
from litematica.core.types import BlockState

column = Cylinder(radius=1.0, height=8.0)
colonnade = LinearArray(child=column, count=6, offset=(4.0, 0.0, 0.0))

block = BlockState("minecraft:chiseled_stone_bricks")
blocks = {pos: block for pos in colonnade.voxelize(shell_thickness=1.0)}
print(f"Colonnade: {len(blocks)} blocks")
```

### Performance notes

O(count × N_points) — one child SDF call per copy per batch, all vectorized.
For `count <= 20` this is fast.  For very large `count`, consider using
`GridPattern` or explicit `Union` with AABB pruning.

---

## RadialArray

**Registry key:** `radial_array`
**Description:** Repeat a shape N times around an axis

### When to use

Pillars around a circular courtyard, teeth on a gear, lanterns around a fountain.
The child occupies its natural position; copies are implied by rotating the query
point backwards before evaluating the child SDF.

### Signature

```python
@dataclass
class RadialArray(BaseShape):
    child:  BaseShape
    count:  int           # >= 1
    axis:   Vec3 = (0.0, 1.0, 0.0)  # rotation axis (auto-normalized)
    center: Vec3 = (0.0, 0.0, 0.0)  # center of rotation
```

Pre-computed fields: `_axis_np` (unit vector), `_center_np`, `_step_rad = 2π / count`.

**Evidence:** `litematica/operations/array.py:144-183`

### SDF

For copy `i`, the query point is rotated by `−i × step_rad` around the axis through
`center` using Rodrigues' formula, then evaluated against the child:

```
sdf(p) = min over i in [0, count) of child.sdf(rotate(p, axis, center, -i×step_rad))
```

Rodrigues rotation (`_rotate_around_axis`):

```python
p' = p - center
k  = unit(axis)
p' = p'·cos_a + cross(k, p')·sin_a + k·dot(k, p')·(1-cos_a)
return p' + center
```

**Evidence:** `litematica/operations/array.py:122-137`, `litematica/operations/array.py:185-207`

### Bounding box

Conservative: a sphere of radius equal to the maximum distance from `center` to any
corner of the child AABB, centered at `center`.

```
radius = max over all 8 child AABB corners of ||corner - center||
bb = (center - radius, center + radius)  # per axis
```

**Evidence:** `litematica/operations/array.py:209-229`

### Voxelize example

```python
from litematica.shapes import Cylinder
from litematica.operations.array import RadialArray
from litematica.operations import translate
from litematica.core.types import BlockState

# 8 pillars arranged in a circle of radius 10
single_pillar = translate(Cylinder(radius=1.0, height=12.0), 10, 0, 0)
ring = RadialArray(child=single_pillar, count=8, axis=(0, 1, 0), center=(0, 0, 0))

block = BlockState("minecraft:stone_bricks")
blocks = {pos: block for pos in ring.voxelize(shell_thickness=1.0)}
print(f"Pillar ring: {len(blocks)} blocks")
```

### Performance notes

O(count × N_points).  `_rotate_around_axis` uses vectorized NumPy (`np.cross`,
element-wise multiply) so the per-copy cost is low.

---

## Mirror

**Registry key:** `mirror`
**Description:** Mirror a shape across the X, Y, or Z plane through the origin

### When to use

Symmetric structures where only one half needs to be designed: castle wings, arch
legs, symmetric facades.

### Signature

```python
@dataclass
class Mirror(BaseShape):
    child: BaseShape
    plane: str = "x"  # one of "x", "y", "z"
```

**Evidence:** `litematica/operations/array.py:236-301`

### SDF

```
sdf(p) = min(child.sdf(p), child.sdf(reflect(p)))
```

where `reflect` flips the sign on the chosen axis:
- `"x"`: `reflect(p) = (-x, y, z)`
- `"y"`: `reflect(p) = (x, -y, z)`
- `"z"`: `reflect(p) = (x, y, -z)`

**Evidence:** `litematica/operations/array.py:266-288`

### Bounding box

The reflected copy's extent on the mirrored axis is `[-hi[a], -lo[a]]`.  The union
of the original and reflected extents:

```
new_lo[a] = min(lo[a], -hi[a])
new_hi[a] = max(hi[a], -lo[a])
```

Other axes are unchanged.

**Evidence:** `litematica/operations/array.py:290-301`

### Voxelize example

```python
from litematica.shapes import Box
from litematica.operations.array import Mirror
from litematica.operations import translate
from litematica.core.types import BlockState

# Design one wing and mirror it
wing = translate(Box(width=10.0, height=4.0, depth=4.0), 5, 0, 0)
building = Mirror(child=wing, plane="x")

block = BlockState("minecraft:stone")
blocks = {pos: block for pos in building.voxelize(shell_thickness=1.0)}
print(f"Symmetric building: {len(blocks)} blocks")
```

### Performance notes

Two child SDF calls per batch (original and reflected points).  Very efficient —
effectively doubles coverage with a single child.

---

## GridPattern

**Registry key:** `grid_pattern`
**Description:** 2-D grid of copies in the XZ plane

### When to use

Tiled floor patterns, forest grids of trees, urban blocks of buildings.

### Signature

```python
@dataclass
class GridPattern(BaseShape):
    child:   BaseShape
    nx:      int    # copies along X, >= 1
    nz:      int    # copies along Z, >= 1
    spacing: Vec3   # (sx, sy, sz); X and Z spacings govern the grid
```

### Implementation

`GridPattern` is implemented as two nested `LinearArray` instances:

```python
# Z row (nz copies along Z with z-spacing)
row   = LinearArray(child, count=nz, offset=(0, sy, sz))
# nx rows along X
inner = LinearArray(row,   count=nx, offset=(sx, 0, 0))
```

All SDF and bounding-box calls delegate to `_inner`.

**Evidence:** `litematica/operations/array.py:308-353`

### SDF

Equivalent to:

```
sdf(p) = min over (i,j) in [0,nx)×[0,nz) of child.sdf(p - i*(sx,0,0) - j*(0,sy,sz))
```

evaluated via the nested `LinearArray` chain.

### Bounding box

Delegates to `_inner.bounding_box()` which applies the union rule of `LinearArray`
twice.

### Voxelize example

```python
from litematica.shapes import Box
from litematica.operations.array import GridPattern
from litematica.core.types import BlockState

# 4×4 grid of 2×2×2 cubes spaced 4 apart
tile = Box(width=2.0, height=2.0, depth=2.0)
grid = GridPattern(child=tile, nx=4, nz=4, spacing=(4.0, 0.0, 4.0))

block = BlockState("minecraft:white_concrete")
blocks = {pos: block for pos in grid.voxelize(shell_thickness=0)}
print(f"Grid: {len(blocks)} blocks")
```

### Performance notes

Cost is `O(nx × nz × N_points)` via the nested `LinearArray` — same complexity as
calling `LinearArray` with `count = nx × nz`.  The abstraction adds no overhead.

---

## Navigation

- [Operations index](index.md)
- [CSG operations](csg.md)
- [Scatter utilities](scatter.md)
- [Shapes index](../shapes/index.md)
