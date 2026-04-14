# Scatter Utilities

> **Diataxis type:** Reference
> **Audience:** [Developer]

**Source:** `litematica/operations/scatter.py`

The scatter module provides two **pure utility functions** — they are not `BaseShape`
subclasses and have no SDF.  They yield integer block coordinates that callers can
use to place any block dict directly, without voxelizing a shape.

Both functions accept a `random.Random` instance for reproducibility.

---

## `poisson_disk_2d`

### When to use

Placing objects that must not cluster too closely together — trees in a forest,
standing stones, mushroom patches, lamp posts.  Poisson-disk sampling guarantees a
minimum Euclidean separation between every pair of returned points while distributing
them more uniformly than a random scatter.

### Signature

```python
def poisson_disk_2d(
    width:        int,
    depth:        int,
    min_distance: float,
    rng:          random.Random,
    k:            int = 30,
) -> Iterator[Tuple[int, int]]:
```

| Parameter | Type | Description |
|---|---|---|
| `width` | `int` | X dimension of the sampling region `[0, width)` |
| `depth` | `int` | Z dimension of the sampling region `[0, depth)` |
| `min_distance` | `float` | Minimum Euclidean separation between any two returned points |
| `rng` | `random.Random` | Seeded RNG for reproducibility |
| `k` | `int` | Candidate attempts per active point (default 30); higher = denser packing |

**Yields:** `(x, z)` integer tuples.

**Evidence:** `litematica/operations/scatter.py:35-146`

### Algorithm — Bridson's Poisson-disk sampling

The implementation follows Bridson (2007) with an integer output stage:

1. **Grid initialization:** Cell size `= min_distance / sqrt(2)` ensures each grid
   cell contains at most one sample.
2. **Seeding:** One random initial point is placed and added to the active list.
3. **Active-list loop:** For each active point, try `k` random candidates in the
   annulus `[min_distance, 2×min_distance]`:
   - Accept if `neighbors_ok(x, z)`: no existing sample within `min_distance`.
   - Add accepted candidates to the sample list and active list.
   - If no candidate accepted after `k` tries, remove the point from the active list.
4. **Integer conversion:** Float positions are floored to `int`.  Duplicate integer
   positions are dropped.  A post-floor distance check re-validates the minimum
   separation (rounding can pull two points closer than `min_distance`).

**Evidence:** `litematica/operations/scatter.py:91-146`

### Grid lookup complexity

`neighbors_ok` checks only the cells within `ceil(min_distance / cell_size) + 1`
of the candidate, bounding neighbor search to a constant number of cells regardless
of total sample count.  Overall time complexity is `O(N)` where `N` is the number
of accepted samples.

### Example

```python
import random
from litematica.operations.scatter import poisson_disk_2d
from litematica.core.types import BlockState

rng = random.Random(42)
oak_log = BlockState("minecraft:oak_log")

blocks: dict = {}
for x, z in poisson_disk_2d(width=64, depth=64, min_distance=5.0, rng=rng):
    # Place a 1-block trunk at y=0
    blocks[(x, 0, z)] = oak_log

print(f"Placed {len(blocks)} trees")
```

### Edge cases

- `min_distance <= 0` raises `ValueError`.
- `width <= 0` or `depth <= 0` raises `ValueError`.
- Very large `min_distance` relative to region size may yield only 1–2 points.
- After integer rounding, the actual returned count can be slightly lower than
  the theoretical Poisson-disk packing density.

---

## `weighted_noise_3d`

### When to use

Blob-like volumetric scatter — mossy stones on a floor, stalactites on a ceiling,
scattered ores, fog-like particle fills.  Unlike `poisson_disk_2d`, `weighted_noise_3d`
fills a 3-D volume rather than a 2-D plane, and density is controlled by a continuous
noise field rather than a minimum-distance constraint.

### Signature

```python
def weighted_noise_3d(
    box:       Vec3IntBox,    # ((min_x, min_y, min_z), (max_x, max_y, max_z))
    scale:     float,         # noise frequency; larger = coarser blobs
    threshold: float,         # noise value [0, 1] above which to include point
    rng:       random.Random,
) -> Iterator[Vec3Int]:
```

| Parameter | Type | Description |
|---|---|---|
| `box` | `Tuple[Vec3Int, Vec3Int]` | Inclusive bounding box `(min, max)` |
| `scale` | `float` | Noise frequency; 0.05–0.3 typical; larger = bigger blobs |
| `threshold` | `float` | Inclusion cutoff in `[0, 1]`; 0 = nearly everything; 1 = almost nothing |
| `rng` | `random.Random` | Seeded RNG for reproducibility |

**Yields:** `(x, y, z)` integer tuples inside `box` that pass the noise threshold.

**Evidence:** `litematica/operations/scatter.py:157-258`

### Algorithm — trilinear value noise

1. **Seed derivation:** `np_seed = rng.randint(0, 2³¹−1)` — derives a NumPy seed
   from the caller's `random.Random` state without exposing NumPy's global RNG.
2. **Lattice construction:** A 3-D array of random values (`np.random.RandomState.rand`)
   is built at lattice corners.  Lattice spacing = `1/scale` blocks; the lattice is
   extended by 2 cells on each side to avoid boundary artifacts.
3. **Per-point noise:** For each integer `(x, y, z)` in `box`, the position is mapped
   to lattice space:
   ```
   fx = x * scale - lx0
   fy = y * scale - ly0
   fz = z * scale - lz0
   ```
   A **trilinear blend** over the 8 surrounding lattice corners is computed:
   ```
   noise = c000*(1-tx)*(1-ty)*(1-tz)
         + c100*tx*(1-ty)*(1-tz)
         + c010*(1-tx)*ty*(1-tz)
         + c110*tx*ty*(1-tz)
         + c001*(1-tx)*(1-ty)*tz
         + c101*tx*(1-ty)*tz
         + c011*(1-tx)*ty*tz
         + c111*tx*ty*tz
   ```
4. Points where `noise >= threshold` are yielded.

**Evidence:** `litematica/operations/scatter.py:183-258`

### Example

```python
import random
from litematica.operations.scatter import weighted_noise_3d
from litematica.core.types import BlockState

rng = random.Random(99)
mossy = BlockState("minecraft:mossy_cobblestone")

box = ((0, 0, 0), (32, 1, 32))   # thin floor layer

blocks: dict = {}
for x, y, z in weighted_noise_3d(box=box, scale=0.15, threshold=0.6, rng=rng):
    blocks[(x, y, z)] = mossy

print(f"Mossy patches: {len(blocks)} blocks")
```

### `scale` guidance

| `scale` | Effect |
|---|---|
| `0.05` | Very large blobs (blob diameter ≈ 20 blocks) |
| `0.15` | Medium blobs (≈ 7 blocks diameter) |
| `0.3` | Fine-grained scatter (≈ 3 blocks diameter) |

### Performance notes

The function uses a triple Python loop over `(x, y, z)` positions in `box`.
For large boxes this is slow.  Consider:

- Restricting to small boxes (< 50³ = 125 000 positions).
- Using `threshold` close to 1.0 to reduce the number of yielded positions.
- Splitting very large fills into multiple smaller calls.

There is no vectorized batch path; the lattice access pattern with per-point
fractional indices does not trivially map to NumPy advanced indexing.

### `scale <= 0` raises `ValueError`.

**Evidence:** `litematica/operations/scatter.py:184`

---

## Navigation

- [Operations index](index.md)
- [CSG operations](csg.md)
- [Array operators](array.md)
- [Shapes index](../shapes/index.md)
