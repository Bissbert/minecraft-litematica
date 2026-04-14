# Export — API Reference

> **Diataxis type:** Reference

**Source:** `litematica/export/litematic.py`

The export module converts a voxelized `Scene` to a `.litematic` file consumable by
the Litematica Minecraft mod. It uses `litemapy` as the only NBT/schematic library
and exposes a single public function: `export_scene`.

---

## Dependency

```python
try:
    from litemapy import Schematic, Region
    from litemapy import BlockState as LitemapyBlockState
except ImportError as e:
    raise SystemExit(
        "This module requires the 'litemapy' library.\n"
        "Install it with:\n"
        "  pip install litemapy\n"
    ) from e
```

**Source:** `litematica/export/litematic.py:29-37`

The `litemapy` import is at module level. If the library is absent, importing
`litematica.export.litematic` raises `SystemExit` immediately with an install
instruction. This is intentional: the module has no useful fallback without `litemapy`.

---

## `_BLOCKSTATE_CACHE`

```python
_BLOCKSTATE_CACHE: Dict[BlockState, LitemapyBlockState] = {}
```

**Source:** `litematica/export/litematic.py:48`

A module-level dictionary that caches translations from the framework's `BlockState`
to `litemapy.BlockState`. The cache key is the framework's `BlockState` (which is
hashable — `litematica/core/types.py:55-57`). The value is the corresponding
`litemapy.BlockState`.

This avoids constructing a new `litemapy.BlockState` for every block in the output
when a scene contains many identical blocks (e.g. a stone sphere uses one `BlockState`
instance for thousands of positions).

The cache is never cleared within a process run. For long-running processes that
export many scenes, this is a small but permanent memory allocation proportional to
the number of distinct block states used across all exports.

### `_to_litemapy(block)`

```python
def _to_litemapy(block: BlockState) -> LitemapyBlockState:
```

**Source:** `litematica/export/litematic.py:51-57`

Translates one framework `BlockState` to `litemapy.BlockState`, using
`_BLOCKSTATE_CACHE` as a look-aside cache.

---

## `export_scene()`

```python
def export_scene(
    scene: Scene,
    output_path: str,
    *,
    multi_region: bool = False,
) -> None:
```

**Source:** `litematica/export/litematic.py:131-158`

Voxelizes `scene` and writes the result to `output_path`.

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `scene` | `Scene` | required | The scene to export. `voxelize()` is called internally. |
| `output_path` | `str` | required | Destination file path. Should end in `.litematic`. |
| `multi_region` | `bool` | `False` | When `True`, attempt to split the block set into multiple `Region` objects using the cluster heuristic. |

### Return / Errors

Returns `None`. Raises `ValueError` if the scene generates no blocks.
Raises `SystemExit` if `litemapy` is not installed.

Logging is emitted at `INFO` level under the `"litematica.export"` logger.

### Example

```python
from litematica.export.litematic import export_scene
from litematica.scene.scene import Scene
from litematica.shapes import Torus
from litematica.materials import get_preset

scene = Scene(name="Ring", author="Dev", seed=7)
scene.add(Torus(major_radius=12, minor_radius=3), get_preset("stone"))

# Single region (default)
export_scene(scene, "ring.litematic")

# Multi-region — attempt cluster split
export_scene(scene, "ring_multi.litematic", multi_region=True)
```

---

## Single-Region Export

**Source:** `litematica/export/litematic.py:161-190` (`_export_single_region`)

All blocks are placed in one `litemapy.Region` whose origin is `(0, 0, 0)`. Block
world-space coordinates are normalised by subtracting the minimum coordinate in each
axis so the region begins at the origin.

```python
region = Region(0, 0, 0, width, height, length)
for (wx, wy, wz), block in blocks.items():
    region[wx - min_x, wy - min_y, wz - min_z] = _to_litemapy(block)
schematic = region.as_schematic(name=..., author=..., description=...)
schematic.save(output_path)
```

---

## Multi-Region Export

**Source:** `litematica/export/litematic.py:193-249` (`_export_multi_region`)

When `multi_region=True`, the block set is first partitioned into connected clusters
using 6-neighbourhood BFS (`_find_clusters`). The splitting heuristic then decides
whether to actually create multiple regions or fall back to single-region.

### Cluster Splitting Heuristic

```mermaid
flowchart TB
    A["export_scene(multi_region=True)"]
    B["_find_clusters(positions)\n6-neighbourhood BFS"]
    C{"clusters >= 2?"}
    D["Compute total bounding-box volume\nof all blocks"]
    E["Compute largest cluster\nbounding-box volume"]
    F{"largest_vol < total_vol * 0.5?"}
    G["Split: each cluster\nbecomes one Region\n(region_0, region_1, ...)"]
    H["Fall back to\nsingle-region export"]
    I["_export_single_region"]
    J["Schematic.save(output_path)"]

    A --> B
    B --> C
    C -->|No - only 1 cluster| H
    C -->|Yes| D
    D --> E
    E --> F
    F -->|Yes - well-separated| G
    F -->|No - one cluster dominates| H
    G --> J
    H --> I
    I --> J
```

_The 50% volume threshold prevents useless splits where one dominant cluster would
generate a large region plus tiny satellite regions with no file-size benefit.
Evidence: `litematica/export/litematic.py:206-231`._

**Split condition in plain English:**

> Split only when the block set has at least two connected components **and** the
> largest component's bounding box occupies less than 50% of the combined bounding
> box of all blocks. If one cluster is dominant (≥ 50%), the split would create one
> huge region and small satellites; packing into a single region is more efficient.

**When splitting does happen**, each cluster becomes a named `Region` (`region_0`,
`region_1`, …) using `_build_region_for_cluster`. Regions are sorted by descending
block count. The schematic's region origins are the `min_schem_x/y/z` of each cluster
in world space, so Litematica places them at the correct world position.

**Source:** `litematica/export/litematic.py:207-249`

### `_find_clusters(positions)`

```python
def _find_clusters(positions: Set) -> List[Set]:
```

**Source:** `litematica/export/litematic.py:67-96`

BFS over the 6-neighbourhood (`±X`, `±Y`, `±Z`). Returns clusters sorted by
descending size. The module docstring notes an informal size guideline of ≤ 10⁵
blocks for this algorithm; beyond that, callers should pre-chunk the build.

### `_build_region_for_cluster(cluster, blocks)`

```python
def _build_region_for_cluster(cluster: Set, blocks: Dict) -> Region:
```

**Source:** `litematica/export/litematic.py:106-123`

Computes per-cluster min/max coordinates, creates a `Region` with those as its
origin, and populates it with the translated block positions.

---

## Complete Export Pipeline

```mermaid
sequenceDiagram
    participant User
    participant ExportScene as export_scene()
    participant Scene
    participant Cache as _BLOCKSTATE_CACHE
    participant Litemapy as litemapy.Schematic

    User->>ExportScene: export_scene(scene, path, multi_region=False)
    ExportScene->>Scene: scene.voxelize()
    Scene-->>ExportScene: Dict[Vec3Int, BlockState]
    ExportScene->>ExportScene: _export_single_region(...)
    loop per (pos, block) pair
        ExportScene->>Cache: _to_litemapy(block)
        Cache-->>ExportScene: LitemapyBlockState
        ExportScene->>Litemapy: region[x, y, z] = litemapy_bs
    end
    ExportScene->>Litemapy: region.as_schematic(name, author, description)
    ExportScene->>Litemapy: schematic.save(path)
    Litemapy-->>User: .litematic file on disk
```

_Evidence: `litematica/export/litematic.py:131-190`._

---

## Logging

The module logs at `INFO` level under logger `"litematica.export"`.

| Log message | Level | Meaning |
|---|---|---|
| `Voxelizing scene '...'` | INFO | Export started |
| `Generated N blocks` | INFO | Voxelization complete |
| `Region size: W x H x L` | INFO | Single-region dimensions |
| `Found N connected cluster(s)` | INFO | Multi-region cluster count |
| `Splitting into N regions (largest cluster X% of total bbox)` | INFO | Split decision taken |
| `Largest cluster occupies X% of bbox — falling back to single-region` | INFO | Split rejected |
| `region_N: N blocks` | DEBUG | Per-cluster block count |
| `Saved: path` | INFO | File written |
| `Saved N-region schematic: path` | INFO | Multi-region file written |

---

## Gotchas

- **`_BLOCKSTATE_CACHE` is process-global.** If block state properties change between
  export calls within the same process (unusual but possible in tests), the cached
  translation will be stale. Restart the process or clear the cache manually:
  `from litematica.export.litematic import _BLOCKSTATE_CACHE; _BLOCKSTATE_CACHE.clear()`
- **Multi-region may produce a single region.** `multi_region=True` is a request, not
  a guarantee. If the heuristic decides not to split, `_export_single_region` is
  called transparently.
- **Block count limit for `_find_clusters`.** At ~10⁵ blocks the BFS is still fast
  (~100 ms). Larger builds may see noticeable clustering time proportional to block
  count.
- **`output_path` is not validated.** If the directory does not exist, `litemapy`'s
  `schematic.save()` will raise an `OSError`.
