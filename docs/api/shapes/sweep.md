# Sweep, Loft, and Path

> **Diataxis type:** Reference
> **Audience:** [Developer]

**Source:** `litematica/shapes/sweep.py`
**Registry keys:** `sweep`, `loft` (Path is not a shape and has no registry key)

These three classes implement path-based swept geometry.  They are marked
**YAML-only** (`parameters: ClassVar[List[ShapeParameter]] = []`) because a
`Path` cannot be expressed as a scalar CLI argument.

---

## Path

`Path` is a plain Python class — **not** a `BaseShape` — that carries an ordered
list of 3-D control points for `Sweep` and `Loft` to consume.

### Signature

```python
class Path:
    def __init__(self, points: List[Vec3], closed: bool = False) -> None:
        # Requires len(points) >= 2
        ...
```

| Attribute | Type | Description |
|---|---|---|
| `points` | `List[Vec3]` | Ordered (x, y, z) control points |
| `closed` | `bool` | If `True`, last segment connects back to `points[0]` |

### Methods

| Method | Returns | Description |
|---|---|---|
| `segments()` | `Iterator[Tuple[Vec3, Vec3]]` | Yields `(start, end)` for each segment |
| `length()` | `float` | Total arc length (sum of Euclidean segment lengths) |
| `_arc_lengths()` | `List[float]` | Cumulative arc length at the **start** of each segment (internal) |
| `_point_bounds()` | `BoundingBox` | AABB of control points only (used by sweep bounding box) |

**Evidence:** `litematica/shapes/sweep.py:38-103`

### Example construction

```python
from litematica.shapes.sweep import Path

path = Path(
    points=[(0, 0, 0), (5, 5, 0), (10, 5, 5), (15, 0, 5)],
    closed=False,
)
print(f"Segments: {len(list(path.segments()))}")
print(f"Total length: {path.length():.2f}")
```

---

## Local frame derivation

This is central to understanding how `Sweep` and `Loft` map a world point into
the coordinate system of each segment.

For each segment the library computes a **rotation matrix** `R_align` that maps the
world Z axis `[0,0,1]` onto the segment direction `seg_dir`.  It uses
Rodrigues' rotation formula (`litematica/shapes/sweep.py:109-138`):

```
axis = normalize(Z × seg_dir)
cos_a = dot(Z, seg_dir)
K    = skew-symmetric matrix of axis
R    = I + sin(a)·K + (1−cos_a)·K²
```

Special cases: if `seg_dir ≈ +Z`, `R = I`; if `seg_dir ≈ −Z`, `R` is a 180° rotation
around X.

A query point `p` is mapped into the segment's local frame by:

1. Translating: `local = p − seg_start`
2. Projecting onto the segment axis: `t = dot(local, seg_dir)` (clamped to `[0, seg_len]`)
3. Computing the transverse component: `transverse = local − t×seg_dir`
4. Rotating into local XY: `local_transverse = R.T @ transverse`
5. Applying twist: `local_transverse = Tz(−twist_rad) @ local_transverse`

The profile SDF is then evaluated at `(local_transverse[0], local_transverse[1], 0)`.

```mermaid
sequenceDiagram
  participant C as Caller
  participant Sw as Sweep.signed_distance
  participant Seg as _sdf_at_segment(i)
  participant P as profile.signed_distance

  C->>Sw: point p (world coords)
  loop for each segment i
    Sw->>Seg: p, seg_idx=i, arc_at_seg
    Seg->>Seg: t = clamp(dot(p-a, d), 0, seg_len)
    Seg->>Seg: nearest = a + t*d
    Seg->>Seg: local_vec = p - nearest
    Seg->>Seg: local_transverse = R.T @ local_vec
    Seg->>Seg: apply twist rotation around Z
    Seg->>P: (local_transverse[0], local_transverse[1], 0.0)
    P-->>Seg: dist
    Seg-->>Sw: dist
  end
  Sw-->>C: min dist over all segments
```

**Caption:** Per-segment frame transformation and profile evaluation inside `Sweep.signed_distance`.
**Evidence:** `litematica/shapes/sweep.py:261-300`, `litematica/shapes/sweep.py:302-309`

---

## Sweep

**Description:** Profile shape swept along a polyline path (YAML-only)

A single `BaseShape` profile is swept along the `Path`.  The SDF at any world
point is the minimum over all segment frame evaluations.

### Signature

```python
@dataclass
class Sweep(BaseShape):
    profile: BaseShape  # cross-section shape; only XY dimensions matter
    path: Path
    twist: float = 0.0  # total rotation (degrees) from start to end of path
```

Cached fields built in `__post_init__` (not user-set):

| Field | Type | Description |
|---|---|---|
| `_seg_starts` | `List[np.ndarray]` | Segment start points (world) |
| `_seg_dirs` | `List[np.ndarray]` | Unit direction vectors |
| `_seg_lens` | `List[float]` | Segment lengths |
| `_seg_R` | `List[np.ndarray]` | 3×3 alignment rotation matrices |
| `_arc_at_seg` | `List[float]` | Arc length at each segment start |
| `_total_len` | `float` | Total path arc length |

**Evidence:** `litematica/shapes/sweep.py:193-259`

### Twist distribution

Twist is linear in arc length.  At a segment starting at arc position `s`:

```
twist_rad(s) = radians(twist × s / total_len)
```

The twist rotation is applied **after** the frame alignment, rotating the query
point around local Z before profile evaluation.

**Evidence:** `litematica/shapes/sweep.py:287-293`

### Bounding box

Conservative: AABB of path control points expanded by `profile_radius + 1`, where
`profile_radius = max(|pbb.min_x|, |pbb.max_x|, |pbb.min_y|, |pbb.max_y|)`.
The `+1` is a one-block voxelization fudge.

**Evidence:** `litematica/shapes/sweep.py:311-327`

### `signed_distance_batch`

Not overridden — uses the base-class scalar loop.  This means voxelization cost
is `O(N_points × N_segments)`.

**Practical guidance:** Limit paths to fewer than 50 segments for interactive use.
For long paths, break the structure into multiple `Sweep` instances and combine with
`Union`.

### Voxelize example

```python
from litematica.shapes import Sphere
from litematica.shapes.sweep import Path, Sweep
from litematica.core.types import BlockState

# Circular arc in XZ sweeping a small sphere profile
import math

pts = [
    (8 * math.cos(math.radians(a)), 0, 8 * math.sin(math.radians(a)))
    for a in range(0, 181, 20)
]
path = Path(pts)
profile = Sphere(radius=1.5)
arch = Sweep(profile=profile, path=path, twist=0.0)

block = BlockState("minecraft:stone_bricks")
blocks = {pos: block for pos in arch.voxelize(shell_thickness=0)}
print(f"Arch: {len(blocks)} blocks")
```

### Serialization

`to_dict` records `path_points`, `path_closed`, and `twist`; the `profile` must be
re-attached in `from_dict` from a companion `"profile"` key in the YAML.

**Evidence:** `litematica/shapes/sweep.py:329-345`

---

## Loft

**Description:** Multiple profiles lofted along a polyline path (YAML-only)

`Loft` extends the Sweep concept to multiple cross-section profiles, each
associated with a portion of the path.

### Signature

```python
@dataclass
class Loft(BaseShape):
    profiles: List[BaseShape]  # at least one; distributed evenly along path
    path: Path
```

### Profile assignment

Each segment `i` gets the profile at index:

```python
profile_idx = round(i / max(n_segs - 1, 1) * (n_profiles - 1))
profile_idx = clamp(profile_idx, 0, n_profiles - 1)
```

This distributes profiles evenly by segment index (not arc length).

**v1 limitation:** No blending between adjacent profiles.  When a query point is
in the zone of segment `i`, only the profile assigned to segment `i` is evaluated.
True parametric interpolation (mixing two adjacent SDFs) is deferred to a future
version.

**Evidence:** `litematica/shapes/sweep.py:382-413`

### Bounding box

Same rule as `Sweep` but using `max_radius` over all profiles.

**Evidence:** `litematica/shapes/sweep.py:441-458`

### Voxelize example

```python
from litematica.shapes import Cylinder, Box
from litematica.shapes.sweep import Path, Loft
from litematica.core.types import BlockState

# Loft from a wide cylinder at the base to a narrow box at the top
path = Path([(0, 0, 0), (0, 5, 0), (0, 12, 0)])
profiles = [
    Cylinder(radius=4.0, height=1.0),   # bottom profile
    Cylinder(radius=2.5, height=1.0),   # mid profile
    Box(width=3.0, height=1.0, depth=3.0),  # top profile
]

loft = Loft(profiles=profiles, path=path)
block = BlockState("minecraft:quartz_block")
blocks = {pos: block for pos in loft.voxelize(shell_thickness=1.0)}
print(f"Loft: {len(blocks)} blocks")
```

### Performance notes

Same `O(N_points × N_segments)` complexity as `Sweep` — no batch override.
Profile switching is per-segment, not per-point, so there is no added cost for
multiple profiles.

---

## Navigation

- [Index](index.md)
- [Primitives](primitives.md)
- [Exotic shapes](exotic.md)
- [HeightmapShape](heightmap.md)
- [Operations index](../operations/index.md)
