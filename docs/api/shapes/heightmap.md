# HeightmapShape

> **Diataxis type:** Reference
> **Audience:** [Developer]

**Source:** `litematica/shapes/heightmap.py`
**Registry key:** `heightmap` (YAML-only — `parameters = []`)
**Description:** Terrain surface defined by a 2-D height grid

---

## Overview

`HeightmapShape` defines a terrain surface by a 2-D NumPy array of normalized height
values in `[0, 1]`.  Every `(x, z)` column has a maximum block height determined by
bilinear interpolation of the grid; blocks at or below that height are solid (negative SDF).

This makes it suitable for:

- Custom terrain patches and hills.
- Image-driven landscape stamps (via `from_png`).
- Gradual slope transitions under medieval or natural builds.

---

## Signature

```python
@dataclass
class HeightmapShape(BaseShape):
    heights:      np.ndarray  # shape (W, D), values in [0, 1]
                              # axis 0 → X, axis 1 → Z
    width:        float       # physical X extent in blocks, > 0
    depth:        float       # physical Z extent in blocks, > 0
    height_scale: float = 1.0 # maximum height in blocks (multiplied by heights)
```

The grid origin is at `(0, 0, 0)`.  X runs from `0` to `width`, Z runs from `0` to
`depth`, Y runs from `0` to `height_scale`.

**Evidence:** `litematica/shapes/heightmap.py:42-87`

---

## SDF formula

```
sdf(p) = p.y − h(p.x, p.z)
```

where `h(x, z)` is the bilinearly interpolated height at `(x, z)`.

- `sdf < 0` — point is below the terrain surface (solid, inside).
- `sdf = 0` — point is exactly on the surface.
- `sdf > 0` — point is above the terrain surface (air, outside).

**Evidence:** `litematica/shapes/heightmap.py:165-169`, `litematica/shapes/heightmap.py:171-176`

---

## Bilinear interpolation

The interpolation maps continuous `(x, z)` coordinates to grid cell indices, then
performs a standard 2-D bilinear blend over the four surrounding grid corners.

### Scalar path (`_interp_height`)

```python
gx = x / width * (W - 1)        # continuous column index
gz = z / depth * (D - 1)        # continuous row index

gx = clamp(gx, 0, W-1-ε)
gz = clamp(gz, 0, D-1-ε)

ix, iz = floor(gx), floor(gz)
fx, fz = gx - ix, gz - iz       # fractional offsets

h = (heights[ix,  iz]  * (1-fx)*(1-fz)
   + heights[ix+1,iz]  * fx    *(1-fz)
   + heights[ix,  iz+1]* (1-fx)* fz
   + heights[ix+1,iz+1]* fx    * fz) * height_scale
```

Out-of-bounds queries are clamped to the nearest valid cell (no wrapping).

**Evidence:** `litematica/shapes/heightmap.py:93-128`

### Vectorized batch path (`_interp_height_batch`)

The same algorithm, implemented with NumPy integer indexing:

```python
gx = np.clip(xs / width * (W-1), 0, W-1-ε)
gz = np.clip(zs / depth * (D-1), 0, D-1-ε)

ix = gx.astype(np.int64)
iz = gz.astype(np.int64)
fx, fz = gx - ix, gz - iz

ix1 = np.minimum(ix + 1, W - 1)
iz1 = np.minimum(iz + 1, D - 1)

h = (heights[ix, iz]   * (1-fx)*(1-fz)
   + heights[ix1, iz]  * fx    *(1-fz)
   + heights[ix, iz1]  * (1-fx)* fz
   + heights[ix1, iz1] * fx    * fz) * height_scale
```

Fancy indexing with `int64` arrays; all operations are NumPy ufuncs.

**Evidence:** `litematica/shapes/heightmap.py:130-159`

---

## Bounding box

```
((0.0, 0.0, 0.0), (width, max_h, depth))
```

where `max_h = np.max(heights) × height_scale`.

The origin is at corner `(0, 0, 0)`, not the center — unlike most primitives.
Translate with `TransformedShape` or `translate()` to reposition.

**Evidence:** `litematica/shapes/heightmap.py:178-183`

---

## `signed_distance_batch`

Overridden with full vectorization:

```python
def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
    # points: (N, 3)
    h = self._interp_height_batch(points[:, 0], points[:, 2])
    return points[:, 1] - h  # (N,)
```

**Evidence:** `litematica/shapes/heightmap.py:171-176`

This is one of the most efficient shapes in the library for large terrain patches:
the batch interpolation avoids any Python loop over points.

---

## `from_png` — Pillow workflow

`HeightmapShape.from_png` loads any Pillow-readable image file as a heightmap.

### Signature

```python
@classmethod
def from_png(
    cls,
    path: str,
    width: float,
    depth: float,
    height_scale: float = 1.0,
) -> "HeightmapShape":
```

### How it works

1. Opens the image with `PIL.Image.open(path).convert("L")` to force grayscale.
2. Converts the pixel array to `float64` and normalizes to `[0, 1]` by dividing by 255.
3. Transposes the array because PIL stores pixels as `(rows=Y-pixel, cols=X-pixel)`
   but `HeightmapShape` expects `heights[x_grid, z_grid]`:
   ```python
   heights = arr.T  # (H, W) → (W, H) i.e. (X-cells, Z-cells)
   ```
4. Pixel intensity 0 (black) maps to height 0; 255 (white) maps to `height_scale`.

### Dependency

Pillow is an **optional** dependency declared under the `[preview]` extras group.
If Pillow is absent, `from_png` raises:

```
ImportError: HeightmapShape.from_png requires Pillow.
Install with: pip install 'litematica-framework[preview]'
```

**Evidence:** `litematica/shapes/heightmap.py:189-228`

### Example

```python
from litematica.shapes import HeightmapShape
from litematica.core.types import BlockState

# Load a 256×256 grayscale PNG; scale to 40 blocks high over a 128×128 area
hm = HeightmapShape.from_png(
    path="terrain/heightmap.png",
    width=128.0,
    depth=128.0,
    height_scale=40.0,
)

grass = BlockState("minecraft:grass_block")
dirt  = BlockState("minecraft:dirt")

blocks = {}
for x, y, z in hm.voxelize(shell_thickness=0):
    # Top surface → grass; subsurface → dirt
    # (shell_thickness=0 fills entire solid volume)
    blocks[(x, y, z)] = grass if y == int(hm._interp_height(x, z)) else dirt

print(f"Terrain: {len(blocks)} blocks")
```

---

## Serialization

`to_dict` encodes the `heights` array as a nested Python list (via `.tolist()`).
For large arrays this can produce very large YAML/JSON.  Consider using `from_png`
and keeping the image file separately.

**Evidence:** `litematica/shapes/heightmap.py:234-251`

---

## Performance notes

| Scenario | Cost |
|---|---|
| Small terrain (64×64 grid, 64×64 block area) | Very fast — one vectorized interpolation |
| Large terrain (512×512 grid, 512×512 block area) | Moderate — 512³ ≈ 134M points; may need chunking |
| `from_png` I/O | One Pillow open + one `np.array` call; negligible vs. voxelization |

For very large heightmaps, consider splitting into a `GridPattern` of smaller
`HeightmapShape` instances or voxelizing in chunks.

---

## Navigation

- [Index](index.md)
- [Primitives](primitives.md)
- [Exotic shapes](exotic.md)
- [Sweep / Loft / Path](sweep.md)
- [Operations index](../operations/index.md)
