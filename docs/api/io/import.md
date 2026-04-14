# Import — API Reference

> **Diataxis type:** Reference

**Source:** `litematica/import_/litematic.py`, `litematica/import_/__init__.py`

The import module reads existing `.litematic` files back into the framework as
`Scene` objects. Each named region in the file becomes one `ImportedRegionComponent`
in the scene, preserving the original structural groupings.

---

## Package Exports

```python
# litematica/import_/__init__.py
from .litematic import load_litematic

__all__ = ["load_litematic"]
```

**Source:** `litematica/import_/__init__.py:8-10`

`load_litematic` is the only public symbol. Everything else in the module is private.

---

## Dependency

```python
try:
    from litemapy import Schematic
except ImportError as e:
    raise SystemExit(
        "This module requires the 'litemapy' library.\n"
        "Install it with:\n"
        "  pip install litemapy\n"
    ) from e
```

**Source:** `litematica/import_/litematic.py:14-21`

Like the export module, `litemapy` is imported at module level. Absence raises
`SystemExit` immediately.

---

## `load_litematic()`

```python
def load_litematic(path: str | Path) -> Scene:
```

**Source:** `litematica/import_/litematic.py:83-143`

Loads a `.litematic` file and returns a `Scene` containing one
`ImportedRegionComponent` per non-empty region.

### Parameters

| Parameter | Type | Description |
|---|---|---|
| `path` | `str \| Path` | Path to the `.litematic` file. Accepts both string and `pathlib.Path`. |

### Returns

A `Scene` whose `name` and `author` come from the schematic's metadata fields
(`schem.name or path.stem`, `schem.author or ""`).

### Region-to-Component Translation

For each region in the schematic:

1. Read the region's schematic-space origin (`region.min_schem_x/y/z()`).
2. Iterate every block position in the region.
3. Skip `minecraft:air` blocks — they would overwrite previously placed blocks when
   the component is later stamped into another scene.
4. Translate from region-local coordinates to schematic-space coordinates by adding
   the origin offset.
5. Normalise the block positions so the minimum occupied coordinate in each axis is
   `(0, 0, 0)`.
6. Wrap the resulting `Dict[Vec3Int, BlockState]` in an `ImportedRegionComponent`.
7. Append the component to the scene.

Empty regions (zero non-air blocks after filtering) are logged at `DEBUG` level and
silently skipped.

**Source:** `litematica/import_/litematic.py:112-140`

### Example

```python
from litematica.import_ import load_litematic

scene = load_litematic("my_castle.litematic")
print(scene.name)               # e.g. "My Castle"
print(len(scene.components))   # one per non-empty region

# Re-export to a new file
scene.save_litematic("my_castle_copy.litematic")

# Inspect block count
blocks = scene.voxelize()
print(f"{len(blocks)} blocks loaded")
```

---

## `_load_blocks_from_schematic()`

```python
def _load_blocks_from_schematic(path: str) -> Dict[Vec3Int, BlockState]:
```

**Source:** `litematica/import_/litematic.py:41-80`

A private function that merges all regions from a schematic into a single flat
coordinate dictionary. Unlike `load_litematic`, this function does **not** preserve
region boundaries — all blocks land in one shared space.

It is used by `StampComponent` (via `_load_stamp_blocks` in
`litematica/core/component.py:499-517`) to load stamp files into the module-level
stamp cache. The function is not part of the public API but is documented here
because it is the internal workhorse for both import paths.

**Normalisation:** After merging, the minimum occupied coordinate is shifted to
`(0, 0, 0)`. This is consistent with how `load_litematic` normalises each region
individually.

**Source:** `litematica/import_/litematic.py:73-80`

---

## `_translate_block_state()`

```python
def _translate_block_state(lm_bs) -> BlockState:
```

**Source:** `litematica/import_/litematic.py:29-38`

Converts a `litemapy.BlockState` to the framework's `BlockState`:

- `lm_bs.id` → `BlockState.id`
- `dict(lm_bs.properties())` → `**properties` kwargs

The framework `BlockState` normalises all property values to strings and sorts them
into a canonical tuple, so two `BlockState` instances constructed from equivalent
litemapy objects compare equal.

---

## The Stamp Cache

`StampComponent` uses a separate module-level cache keyed on `(path, mtime)` rather
than the raw block data, enabling efficient repeated stamping of the same file:

```python
# litematica/core/component.py:496
_STAMP_CACHE: Dict[Tuple[str, float], Dict[Vec3Int, BlockState]] = {}
```

The cache entry is populated on the first `build()` call and reused on subsequent
calls for the same `(path, mtime)` combination. If the file is modified on disk, the
new `mtime` produces a cache miss and the file is re-parsed.

**Evidence:** `litematica/core/component.py:499-517`

---

## Coordinate Normalisation — Detail

Both `load_litematic` and `_load_blocks_from_schematic` normalise block positions.
The two functions normalise at different scopes:

| Function | Normalisation scope |
|---|---|
| `load_litematic` | Per-region: each `ImportedRegionComponent` starts at `(0, 0, 0)` independently |
| `_load_blocks_from_schematic` | Whole-file: all regions merged, then normalised once |

This means that when `load_litematic` creates multiple `ImportedRegionComponent`s,
each component's block positions start at the origin. The relative positions between
regions are **not** preserved in the per-component blocks dict. To compose loaded
regions spatially, set the `offset` parameter on each `ImportedRegionComponent` after
construction.

```python
from litematica.import_ import load_litematic
from litematica.core.component import ImportedRegionComponent

scene = load_litematic("two_towers.litematic")
# Move the second region 20 blocks along X
comp = scene.components[1]
assert isinstance(comp, ImportedRegionComponent)
comp.offset = (20, 0, 0)
```

---

## Logging

Logged under `"litematica.import_"`.

| Message | Level | Meaning |
|---|---|---|
| `Loading .litematic: <path>` | INFO | Load started |
| `Region '<name>'` | DEBUG | Per-region processing started |
| `(empty region, skipped)` | DEBUG | Region had zero non-air blocks |
| `Loaded N non-air blocks` | DEBUG | Per-region block count |
| `Scene '<name>': N components loaded` | INFO | Load complete |

---

## Gotchas

- **Air blocks are omitted.** The imported component will never place `minecraft:air`,
  so it is safe to layer imported regions on top of existing scene content.
- **Region boundary information is lost per-component.** Each `ImportedRegionComponent`
  normalises to `(0, 0, 0)`. Spatial relationships between regions must be reconstructed
  manually via the `offset` field.
- **`ImportedRegionComponent` is not serializable to YAML/JSON.** Its `blocks` dict is
  too large. Use `StampComponent` (which stores only the file path) if you need to
  persist a reference to the imported file.
- **`litemapy` must be installed.** The `SystemExit` on missing dependency means any
  `from litematica.import_ import ...` call fails without the library.
