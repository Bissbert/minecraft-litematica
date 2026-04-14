# Exotic Shapes

> **Diataxis type:** Reference
> **Audience:** [Developer]

The four exotic shapes share two characteristics that distinguish them from the
[primitives](primitives.md):

1. They do **not** provide a hand-written `signed_distance_batch` override.
   They fall back to the base-class scalar loop (`litematica/core/shape.py:96-109`)
   or delegate to an internal `Union` that does provide per-child AABB pruning.
2. Their SDFs are either iterative approximations (Helix, CurvedRoof) or
   composite assemblies (CrystalCluster, CrenellatedCylinder) rather than closed-form
   expressions.

---

## Helix

**Source:** `litematica/shapes/helix.py`
**Registry key:** `helix`
**Description:** Spiral helix shape around Y axis

### When to use

Spiral staircases, twisted columns, magical particle trails baked into a structure.
The helix sits on the Y=0 plane and spirals upward.

### Signature

```python
@dataclass
class Helix(BaseShape):
    radius:    float  # distance from Y-axis to helix center line, min 0.1
    height:    float  # total height of the spiral, min 0.1
    turns:     float  # number of complete 360° rotations, min 0.1
    thickness: float  # tube radius around the center line, min 0.1
```

### SDF algorithm (iterative approximation)

The helix center line at parameter `t ∈ [0,1]` is:

```
H(t) = (radius × cos(2π × turns × t),
         height × t,
         radius × sin(2π × turns × t))
```

Finding the nearest `t` to a query point `p` requires solving `d/dt ||p - H(t)||² = 0`,
which has no closed form.  The implementation uses **5 Newton–Raphson iterations**
starting from the Y-projection of `p`:

```
t₀   = clamp(p.y / height, 0, 1)
ω    = 2π × turns
H'(t) = (-radius·ω·sin(ωt), height, radius·ω·cos(ωt))
Δt   = dot(p - H(t), H'(t)) / ||H'(t)||²
t   += Δt  (clamped to [0,1])
```

After 5 iterations the distance to `H(t_final)` is returned minus `thickness`.

An early-rejection guard short-circuits for points outside the height band
`[-thickness, height + thickness]` (`litematica/shapes/helix.py:92-97`).

**Evidence:** `litematica/shapes/helix.py:76-148`

### Bounding box

```
(-(radius+thickness), 0, -(radius+thickness))  to  (radius+thickness, height, radius+thickness)
```

**Evidence:** `litematica/shapes/helix.py:150-154`

### `signed_distance_batch`

Not overridden — uses the `BaseShape` scalar loop.  Voxelizing a helix is
significantly slower than voxelizing a primitive of similar bounding-box volume.

**Practical guidance:** keep bounding boxes small by tuning `radius` and
`height`; prefer `turns <= 5` for interactive use.

### Voxelize example

```python
from litematica.shapes import Helix
from litematica.core.types import BlockState

stair = Helix(radius=4.0, height=16.0, turns=2.0, thickness=1.2)
block = BlockState("minecraft:oak_planks")

blocks = {pos: block for pos in stair.voxelize(shell_thickness=0)}
print(f"Helix: {len(blocks)} blocks")
```

---

## CrystalCluster

**Source:** `litematica/shapes/crystal_cluster.py`
**Registry key:** `crystal_cluster`
**Description:** Natural crystal formation cluster

### When to use

Amethyst geodes, magical shrines, fantasy dungeon decorations.  A single
`CrystalCluster` replaces 10+ manually positioned cones.

### Signature

```python
@dataclass
class CrystalCluster(BaseShape):
    base_radius:      float  # central base cone radius, min 0.1
    cluster_height:   float  # overall structure height, min 0.1
    num_crystals:     int    # protruding spikes, range [3, 8], default 5
    crystal_variance: float  # angular randomness 0.0–1.0, default 0.3
    seed:             int    # RNG seed for reproducibility, default 42
```

### Internal composition

`__post_init__` builds the structure from primitives:

1. A `Cone` base (`height = cluster_height × 0.4`, `radius = base_radius`).
2. `num_crystals` smaller `Cone` shapes positioned radially at
   `radial_distance = base_radius × 0.7`, elevated by `base_height × 0.5`, and
   rotated/tilted by a seeded `random.Random` instance.
3. All cones are wrapped into a `Union` for SDF evaluation.

**Known limitation:** The internal `Union` used for `signed_distance` does not apply
the rotation/tilt transforms to the crystal cones — only their position offsets are
applied.  The visual result is slightly inaccurate for the individual crystal SDFs,
but voxelization at typical block resolution is acceptable.

**Evidence:** `litematica/shapes/crystal_cluster.py:88-165`

### SDF delegation

```python
def signed_distance(self, point: Vec3) -> float:
    return self._shape.signed_distance(point)  # delegates to Union
```

`Union.signed_distance_batch` applies per-child AABB pruning, so the effective
cost scales with `num_crystals` child evaluations.

**Evidence:** `litematica/shapes/crystal_cluster.py:167-183`

### Bounding box

Conservative estimate: `1.5 × base_radius` in XZ, `cluster_height` in Y.

```
((-1.5×r, 0, -1.5×r), (1.5×r, cluster_height, 1.5×r))
```

**Evidence:** `litematica/shapes/crystal_cluster.py:185-202`

### Voxelize example

```python
from litematica.shapes import CrystalCluster
from litematica.core.types import BlockState

cluster = CrystalCluster(
    base_radius=3.0,
    cluster_height=8.0,
    num_crystals=6,
    crystal_variance=0.4,
    seed=7,
)
amethyst = BlockState("minecraft:amethyst_block")

blocks = {pos: amethyst for pos in cluster.voxelize(shell_thickness=0)}
print(f"Crystal cluster: {len(blocks)} blocks")
```

### Performance notes

Delegates to `Union.signed_distance_batch` which applies per-child AABB pruning.
Still slower than primitives because each child is a scalar-looping `Cone`.

---

## CurvedRoof

**Source:** `litematica/shapes/curved_roof.py`
**Registry key:** `curved_roof`
**Description:** East Asian curved roof with concave profile

### When to use

Traditional Chinese, Japanese, Korean, or Thai roofs.  Replaces `Pyramid` when
an authentic concave eave profile and upturned corners are required.
`curvature=0.0` degenerates to a linear pyramid; `curvature=1.0` gives maximum
concave dip.

### Signature

```python
@dataclass
class CurvedRoof(BaseShape):
    base_width:    float  # X base extent, min 0.1
    base_depth:    float  # Z base extent, min 0.1
    height:        float  # peak height at ridge, min 0.1
    curvature:     float  # concavity 0.0–1.0, default 0.5
    corner_upturn: float  # upturn angle in degrees 0–30, default 15.0
```

### SDF algorithm

The `signed_distance` method computes a **position-dependent effective height**
via `_compute_effective_height(x, z)`:

```
dist_x = |x| / (base_width/2)           # normalized [0,1]
dist_z = |z| / (base_depth/2)           # normalized [0,1]
t      = max(dist_x, dist_z)            # Chebyshev distance to edge

# Concave curve (cosine approximation of catenary):
curve_factor = 1 - curvature × (cos(t×π) + 1) / 2

# Corner upturn:
corner_factor = dist_x × dist_z         # 1 at corners, 0 on edges
upturn_height = corner_factor × tan(corner_upturn°) × height × 0.3

effective_height = height × curve_factor + upturn_height
```

The Y-taper and SDF combination then follow the same box-like formula used by
`Pyramid`.

**Evidence:** `litematica/shapes/curved_roof.py:89-180`

### Bounding box

```
((-bw/2, 0, -bd/2), (bw/2, height + max_upturn, bd/2))
```

where `max_upturn = tan(corner_upturn°) × height × 0.3`.

**Evidence:** `litematica/shapes/curved_roof.py:182-202`

### `signed_distance_batch`

Not overridden — uses the base-class scalar loop because `_compute_effective_height`
is a per-(x,z) computation that is not trivially vectorizable.

### Voxelize example

```python
from litematica.shapes import CurvedRoof
from litematica.core.types import BlockState

roof = CurvedRoof(
    base_width=16.0,
    base_depth=12.0,
    height=6.0,
    curvature=0.6,
    corner_upturn=20.0,
)
tile = BlockState("minecraft:cyan_terracotta")

blocks = {pos: tile for pos in roof.voxelize(shell_thickness=1.0)}
print(f"Curved roof: {len(blocks)} blocks")
```

---

## CrenellatedCylinder

**Source:** `litematica/shapes/crenellated_cylinder.py`
**Registry key:** `crenellated_cylinder`
**Description:** Cylinder with evenly-spaced crenellations (battlements)

### When to use

Medieval tower tops, castle wall turrets, fortification battlements.

### Signature

```python
@dataclass
class CrenellatedCylinder(BaseShape):
    radius:        float  # cylinder radius
    height:        float  # total structure height (base + merlons)
    merlon_count:  int    # battlements around circumference, default 12
    merlon_height: float  # height of each merlon above base, default 1.2
    merlon_width:  float  # tangential width of each merlon, default 0.8
    merlon_depth:  float  # radial depth of each merlon, default 0.5
```

Note: `CrenellatedCylinder` does not declare `shape_name` or `shape_description`
class variables — it was added before the convention was established.
`from_dict` is present but `to_dict` is absent from the current implementation.

### Internal composition

`__post_init__` builds:

1. A base `Cylinder` of `height - merlon_height` (minimum 0.1).
2. `merlon_count` `Box` instances positioned at `angle = 2π i / merlon_count`,
   each at `x = (radius - merlon_depth/2) × cos(angle)`,
   `z = (radius - merlon_depth/2) × sin(angle)`, `y = base_height + merlon_height/2`.
3. All shapes are collected into a `Union` for SDF delegation.

**Known limitation:** Merlon rotation transforms are computed and stored (`_merlons`
list of `(Box, Transform)` pairs) but the `Union` for SDF evaluation ignores them.
Only position offsets are applied, not the rotation around Y.

**Evidence:** `litematica/shapes/crenellated_cylinder.py:41-83`

### Bounding box

```
(-(radius + merlon_depth), 0, -(radius + merlon_depth))
  to
(radius + merlon_depth, height, radius + merlon_depth)
```

**Evidence:** `litematica/shapes/crenellated_cylinder.py:98-112`

### `signed_distance_batch`

Not overridden — delegates to `Union.signed_distance` via the scalar path.

### Voxelize example

```python
from litematica.shapes import CrenellatedCylinder
from litematica.core.types import BlockState

tower_top = CrenellatedCylinder(
    radius=6.0,
    height=5.0,
    merlon_count=16,
    merlon_height=1.5,
    merlon_width=1.0,
    merlon_depth=0.6,
)
block = BlockState("minecraft:cobblestone")

blocks = {pos: block for pos in tower_top.voxelize(shell_thickness=1.0)}
print(f"Battlements: {len(blocks)} blocks")
```

### Performance notes

`merlon_count` child evaluations per query point via the internal `Union`.
AABB pruning eliminates most children for any given point.  For `merlon_count <= 20`
voxelization is fast enough for interactive use.

---

## Navigation

- [Index](index.md)
- [Primitives](primitives.md)
- [Sweep / Loft / Path](sweep.md)
- [HeightmapShape](heightmap.md)
- [Operations index](../operations/index.md)
