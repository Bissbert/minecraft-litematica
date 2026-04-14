# Primitive Shapes

> **Diataxis type:** Reference
> **Audience:** [Developer]

This page documents the ten vectorized primitive shapes.  All have a hand-written
`signed_distance_batch` override that operates on an `(N, 3)` NumPy array without any
Python-level loop.  See [index.md](index.md) for the full registry table and the
`BaseShape` contract.

---

## Box

**Source:** `litematica/shapes/box.py`
**Registry key:** `box`
**Description:** Axis-aligned box with width, height, and depth

### When to use

Any rectangular volume — walls, floors, foundations, frame members.  The simplest and
fastest shape.

### Signature

```python
@dataclass
class Box(BaseShape):
    width: float   # X extent, min 0.1
    height: float  # Y extent, min 0.1
    depth: float   # Z extent, min 0.1
```

Class method: `Box.cube(size: float) -> Box`

### SDF formula

Let `q = abs(p) - (w/2, h/2, d/2)`.

```
sdf(p) = length(max(q, 0)) + min(max(q.x, q.y, q.z), 0)
```

- `max(q, 0)` is the per-axis distance beyond the half-extent (zero when inside on that axis).
- `length(max(q, 0))` is the exterior distance to the nearest corner, edge, or face.
- `min(max(q), 0)` is the interior distance to the nearest face (negative inside).

**Evidence:** `litematica/shapes/box.py:64-108`

### Bounding box

```
((-w/2, -h/2, -d/2), (w/2, h/2, d/2))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # points: (N, 3)
    # returns: (N,)
```

`q = abs(points) - half`; outside via `np.linalg.norm(np.maximum(q, 0), axis=1)`;
inside via `np.minimum(np.max(q, axis=1), 0)`.

**Evidence:** `litematica/shapes/box.py:92-108`

### Voxelize example

```python
from litematica.shapes import Box
from litematica.core.types import BlockState

shape = Box(width=6.0, height=4.0, depth=6.0)
stone = BlockState("minecraft:stone")

blocks: dict = {}
for x, y, z in shape.voxelize(shell_thickness=1.0):
    blocks[(x, y, z)] = stone

print(f"{len(blocks)} blocks in shell")
```

### Performance notes

`signed_distance_batch` is fully vectorized.  A 64×64×64 bounding-box evaluation (262 144
points) executes in a single NumPy call with no Python loop.

---

## Sphere

**Source:** `litematica/shapes/sphere.py`
**Registry key:** `sphere`
**Description:** Sphere with configurable radius

### When to use

Domes of uniform curvature, decorative orbs, explosion craters (inverted via CSG Difference).

### Signature

```python
@dataclass
class Sphere(BaseShape):
    radius: float  # min 0.1
```

### SDF formula

```
sdf(p) = ||p|| - r
```

The exact Euclidean distance to the sphere surface — the simplest possible SDF.

**Evidence:** `litematica/shapes/sphere.py:44-55`

### Bounding box

```
((-r, -r, -r), (r, r, r))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # points: (N, 3)
    return np.linalg.norm(points, axis=1) - self.radius
```

**Evidence:** `litematica/shapes/sphere.py:53-55`

### Voxelize example

```python
from litematica.shapes import Sphere
from litematica.core.types import BlockState

shape = Sphere(radius=8.0)
block = BlockState("minecraft:polished_andesite")

blocks = {pos: block for pos in shape.voxelize(shell_thickness=0)}
print(f"Solid sphere: {len(blocks)} blocks")
```

### Performance notes

Single `np.linalg.norm` call — the least expensive batch operation in the library.

---

## Cylinder

**Source:** `litematica/shapes/cylinder.py`
**Registry key:** `cylinder`
**Description:** Cylinder along Y axis with radius and height

### When to use

Tower bodies, well shafts, pillars, circular walls.  Oriented along Y; rotate via
`TransformedShape` for other axes.

### Signature

```python
@dataclass
class Cylinder(BaseShape):
    radius: float  # min 0.1
    height: float  # min 0.1; extends from -height/2 to +height/2
```

### SDF formula

Let `d_r = sqrt(x²+z²) - r` (radial distance beyond the tube wall) and
`d_a = |y| - h/2` (axial distance beyond the caps).

```
sdf(p) = length(max(d_r, 0), max(d_a, 0)) + min(max(d_r, d_a), 0)
```

- Exterior uses the 2-D corner formula on `(d_r, d_a)`.
- Interior uses the maximum of both signed distances (nearest surface).

**Evidence:** `litematica/shapes/cylinder.py:54-93`

### Bounding box

```
((-r, -h/2, -r), (r, h/2, r))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # d_radial: (N,) — radial distance in XZ plane
    # d_axial:  (N,) — axial distance along Y
    # returns:  (N,)
```

**Evidence:** `litematica/shapes/cylinder.py:80-93`

### Voxelize example

```python
from litematica.shapes import Cylinder
from litematica.core.types import BlockState

tower = Cylinder(radius=5.0, height=20.0)
bricks = BlockState("minecraft:stone_bricks")

blocks = {pos: bricks for pos in tower.voxelize(shell_thickness=1.5)}
print(f"Tower shell: {len(blocks)} blocks")
```

### Performance notes

Two vectorized intermediate arrays (`d_radial`, `d_axial`); no Python loop.

---

## Ellipsoid

**Source:** `litematica/shapes/ellipsoid.py`
**Registry key:** `ellipsoid`
**Description:** Ellipsoid with three independent radii

### When to use

Squashed or stretched spheres — blob rooftops, organic terrain features, dragon eggs.
`Ellipsoid.sphere_from_ellipsoid(r)` is a compatibility alias for `Sphere(r)`.

### Signature

```python
@dataclass
class Ellipsoid(BaseShape):
    radius_x: float  # min 0.1
    radius_y: float  # min 0.1
    radius_z: float  # min 0.1
```

Class method: `Ellipsoid.sphere_from_ellipsoid(radius: float) -> Ellipsoid`

### SDF formula (approximation)

The true ellipsoid SDF has no closed form.  The implementation uses a normalized-space
approximation scaled by `min(rx, ry, rz)`:

```
n = p / (rx, ry, rz)
sdf(p) ≈ (||n|| - 1) × min(rx, ry, rz)
```

This is exact on the surface and accurate enough for block-resolution voxelization.
It over-estimates distance near the major axes, so shell voxelization stays safe.

**Evidence:** `litematica/shapes/ellipsoid.py:67-97`

### Bounding box

```
((-rx, -ry, -rz), (rx, ry, rz))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # Divides by radii array (1,3), calls np.linalg.norm on (N,3), scales
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/ellipsoid.py:91-97`

### Voxelize example

```python
from litematica.shapes import Ellipsoid
from litematica.core.types import BlockState

shape = Ellipsoid(radius_x=8.0, radius_y=4.0, radius_z=8.0)
block = BlockState("minecraft:white_concrete")

blocks = {pos: block for pos in shape.voxelize(shell_thickness=1.0)}
print(f"Flattened ellipsoid: {len(blocks)} blocks")
```

### Performance notes

One division, one `np.linalg.norm`, one multiplication — nearly as fast as `Sphere`.

---

## Cone

**Source:** `litematica/shapes/cone.py`
**Registry key:** `cone`
**Description:** Cone along Y axis with base radius and height

### When to use

Spire tips, conical roofs, mountain peaks, stalactites/stalagmites.

### Signature

```python
@dataclass
class Cone(BaseShape):
    radius: float  # base radius, min 0.1
    height: float  # min 0.1; base at y=-h/2, tip at y=+h/2
```

### SDF formula

The radius tapers linearly from `radius` at the base (`y = -h/2`) to zero at the tip
(`y = +h/2`):

```
taper = clamp((y + h/2) / h, 0, 1)
r_y   = radius × (1 - taper)
d_r   = sqrt(x²+z²) - r_y
d_a   = |y| - h/2
sdf   = length(max(d_r,0), max(d_a,0)) + min(max(d_r, d_a), 0)
```

**Evidence:** `litematica/shapes/cone.py:54-99`

### Bounding box

```
((-radius, -h/2, -radius), (radius, h/2, radius))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # taper, r_at_y computed per-row; d_radial, d_axial computed vectorized
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/cone.py:85-99`

### Voxelize example

```python
from litematica.shapes import Cone
from litematica.core.types import BlockState

spire = Cone(radius=4.0, height=12.0)
block = BlockState("minecraft:dark_oak_log")

blocks = {pos: block for pos in spire.voxelize(shell_thickness=0)}
print(f"Solid spire: {len(blocks)} blocks")
```

### Performance notes

`np.clip` and per-row `r_at_y` computation; all vectorized.

---

## Capsule

**Source:** `litematica/shapes/capsule.py`
**Registry key:** `capsule`
**Description:** Capsule (cylinder with rounded caps) along Y axis

### When to use

Pill-shaped columns, stalactites with smooth tips, rounded barrels.
Total height = `height + 2 × radius`.

### Signature

```python
@dataclass
class Capsule(BaseShape):
    radius: float  # tube and cap radius, min 0.1
    height: float  # cylindrical section length only, min 0.1
```

### SDF formula

The capsule is a line segment (the central Y axis from `−h/2` to `+h/2`) thickened by
`radius`.  Find the nearest point on the segment via clamped projection:

```
pa_y = y + h/2
t    = clamp(pa_y / h, 0, 1)
closest = (x, pa_y - h×t, z)
sdf(p) = ||closest|| - radius
```

**Evidence:** `litematica/shapes/capsule.py:58-93`

### Bounding box

```
((-r, -(h/2+r), -r), (r, h/2+r, r))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # pa_y shift, np.clip, vectorized dist_to_axis, minus radius
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/capsule.py:95-111`

### Voxelize example

```python
from litematica.shapes import Capsule
from litematica.core.types import BlockState

pill = Capsule(radius=3.0, height=8.0)
block = BlockState("minecraft:smooth_quartz")

blocks = {pos: block for pos in pill.voxelize(shell_thickness=1.0)}
print(f"Capsule shell: {len(blocks)} blocks")
```

### Performance notes

Single clamped projection followed by `np.sqrt`; fully vectorized.

---

## Torus

**Source:** `litematica/shapes/torus.py`
**Registry key:** `torus`
**Description:** Torus (donut) with major and minor radii

### When to use

Ring-shaped structures, circular walkways, magical portals.  Lies in the XZ plane;
use `rotate_x` to orient vertically.

### Signature

```python
@dataclass
class Torus(BaseShape):
    major_radius: float  # R — center to tube center, min 0.1
    minor_radius: float  # r — tube radius; must be < major_radius
```

Constraint: `minor_radius < major_radius`.

Class method: `Torus.from_outer_thickness(outer_radius, thickness) -> Torus`
computes `minor_radius = thickness/2`, `major_radius = outer_radius - minor_radius`.

### SDF formula

```
q    = sqrt(x²+z²) - R      # distance from Y-axis in XZ minus major circle
sdf  = sqrt(q²+y²) - r
```

**Evidence:** `litematica/shapes/torus.py:62-78`

### Bounding box

```
(-(R+r), -r, -(R+r))  to  (R+r, r, R+r)
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    q = np.sqrt(points[:,0]**2 + points[:,2]**2) - self.major_radius
    return np.sqrt(q**2 + points[:,1]**2) - self.minor_radius
```

**Evidence:** `litematica/shapes/torus.py:74-78`

### Voxelize example

```python
from litematica.shapes import Torus
from litematica.core.types import BlockState

ring = Torus(major_radius=10.0, minor_radius=2.0)
block = BlockState("minecraft:chiseled_stone_bricks")

blocks = {pos: block for pos in ring.voxelize(shell_thickness=0)}
print(f"Ring: {len(blocks)} blocks")
```

### Performance notes

Two `np.sqrt` calls; no Python loop.

---

## Pyramid

**Source:** `litematica/shapes/pyramid.py`
**Registry key:** `pyramid`
**Description:** Pyramid with rectangular base and height

### When to use

Egyptian-style structures, roof caps over rectangular towers.
`Pyramid.square_pyramid(base_size, height)` is a convenience constructor.

### Signature

```python
@dataclass
class Pyramid(BaseShape):
    base_width: float  # X extent at base, min 0.1
    base_depth: float  # Z extent at base, min 0.1
    height: float      # min 0.1; base at y=-h/2, tip at y=+h/2
```

### SDF formula

Cross-section half-extents taper linearly with height:

```
taper = clamp((y + h/2) / h, 0, 1)
hx    = (base_width/2) × (1 - taper)
hz    = (base_depth/2) × (1 - taper)
dx    = |x| - hx
dz    = |z| - hz
dy    = |y| - h/2
sdf   = length(max(dx,0), max(dy,0), max(dz,0)) + min(max(dx,dy,dz), 0)
```

**Evidence:** `litematica/shapes/pyramid.py:67-121`

### Bounding box

```
((-bw/2, -h/2, -bd/2), (bw/2, h/2, bd/2))
```

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # taper, hx, hz computed per-row via np.clip; dx/dy/dz via np.abs
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/pyramid.py:103-121`

### Voxelize example

```python
from litematica.shapes import Pyramid
from litematica.core.types import BlockState

pyr = Pyramid.square_pyramid(base_size=12.0, height=10.0)
sand = BlockState("minecraft:sandstone")

blocks = {pos: sand for pos in pyr.voxelize(shell_thickness=0)}
print(f"Pyramid: {len(blocks)} blocks")
```

### Performance notes

Same pattern as `Cone`; taper is a single vectorized `np.clip` operation.

---

## Plane

**Source:** `litematica/shapes/plane.py`
**Registry key:** `plane`
**Description:** Infinite 2D plane for CSG operations

### When to use

Not directly voxelizable on its own (bounding box is a ±1000 sentinel).
Primary use: as the second operand of `Intersection` or `Difference` to slice another
shape along a flat surface.

```python
# Cut top off a sphere
from litematica.operations import Difference
from litematica.shapes import Sphere, Plane

half_sphere = Difference(base=Sphere(10), subtract=[Plane.horizontal(0)])
```

### Signature

```python
@dataclass
class Plane(BaseShape):
    normal_x: float  # default 0.0
    normal_y: float  # default 1.0
    normal_z: float  # default 0.0
    distance: float  # default 0.0; signed distance from origin along normal
```

The normal is automatically unit-normalized in `__post_init__` — passing unnormalized
values is safe (`litematica/shapes/plane.py:71-85`).

Convenience constructors:
- `Plane.horizontal(y)` — normal `(0,1,0)` at height `y`
- `Plane.vertical_x(x)` — normal `(1,0,0)` at position `x`
- `Plane.vertical_z(z)` — normal `(0,0,1)` at position `z`

### SDF formula

```
sdf(p) = dot(n, p) - d
```

Positive on the side the normal points toward, negative on the opposite side.

**Evidence:** `litematica/shapes/plane.py:87-111`

### Bounding box

Returns `((-1000,-1000,-1000), (1000,1000,1000))` — a sentinel indicating
infinite extent (`litematica/shapes/plane.py:113-123`).
CSG operators that contain a Plane use the bounds of the other operand to limit
the voxelization region.

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    normal = np.array([self.normal_x, self.normal_y, self.normal_z])
    return points @ normal - self.distance
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/plane.py:108-111`

### Performance notes

A single matrix–vector multiply (`@`); essentially free.

---

## Dome

**Source:** `litematica/shapes/dome.py`
**Registry key:** `dome`
**Description:** Dome (half-ellipsoid) with flat base

### When to use

Mosque domes, igloo roofs, any half-ellipsoid with a flat underside.
`Dome.hemisphere(radius)` creates a perfect hemisphere.

### Signature

```python
@dataclass
class Dome(BaseShape):
    radius: float  # XZ base radius, min 0.1
    height: float  # Y semi-axis, min 0.1; sits above y=0
```

### SDF formula

CSG intersection of an ellipsoid with the `y >= 0` half-space:

```
ellipsoid_sdf = (||p / (r, h, r)|| - 1) × min(r, h)
plane_sdf     = -y                          # negative = above y=0
sdf(p)        = max(ellipsoid_sdf, plane_sdf)
```

The ellipsoid SDF is the same scaled-normalized approximation used by `Ellipsoid`.

**Evidence:** `litematica/shapes/dome.py:57-117`

### Bounding box

```
((-r, 0, -r), (r, h, r))
```

Note: the dome sits on the Y=0 plane, not centered at the origin.

### Vectorized batch signature

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # Vectorized ellipsoid SDF via np.linalg.norm on normalized points (N,3)
    # Intersected with plane via np.maximum(ellipsoid_dist, -points[:,1])
    # points: (N, 3)  returns: (N,)
```

**Evidence:** `litematica/shapes/dome.py:104-117`

### Voxelize example

```python
from litematica.shapes import Dome
from litematica.core.types import BlockState

dome = Dome(radius=10.0, height=7.0)
block = BlockState("minecraft:smooth_sandstone")

blocks = {pos: block for pos in dome.voxelize(shell_thickness=1.0)}
print(f"Dome shell: {len(blocks)} blocks")
```

### Performance notes

Two `np.linalg.norm` calls (one for ellipsoid, one for normals if needed) plus
`np.maximum`; all vectorized.

---

## Navigation

- [Index](index.md)
- [Exotic shapes](exotic.md)
- [Sweep / Loft / Path](sweep.md)
- [HeightmapShape](heightmap.md)
- [Operations index](../operations/index.md)
