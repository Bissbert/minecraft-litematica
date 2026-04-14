# `litematica/core/types.py` — Core Types

> **Diataxis type:** Reference

## Overview

`types.py` is the zero-dependency vocabulary module for the entire framework. It establishes three categories of definitions:

1. **Coordinate aliases** (`Vec3`, `Vec3Int`, `BoundingBox`) — lightweight `Tuple` type aliases that avoid the overhead of dataclasses while keeping type-checker annotations readable everywhere in the codebase.
2. **Block identity** (`BlockState`, `BlockLike`, `to_block_state`, `AIR`) — the authoritative representation of a placed Minecraft block, including its optional state properties. This mirrors the `litemapy.BlockState` constructor interface deliberately so that call sites can swap implementations with only an import change.
3. **Coercion utilities** — `to_block_state` normalises the `BlockLike` union type so higher layers never have to branch on string vs. object.

Because `types.py` imports nothing from within `litematica`, it is safe to import from any other module without risk of circular dependencies. All other `core` modules import from it.

Source file: `litematica/core/types.py`

---

## Type Aliases

### `Vec3`

```python
Vec3 = Tuple[float, float, float]
```

Three-dimensional floating-point coordinates used for geometric calculations. Shapes, transforms, and material `select_block` calls all accept or return `Vec3`. (`litematica/core/types.py:8`)

### `Vec3Int`

```python
Vec3Int = Tuple[int, int, int]
```

Three-dimensional integer coordinates used for Minecraft block positions. `voxelize` yields `Vec3Int`; `BuildContext.blocks` is keyed by `Vec3Int`. (`litematica/core/types.py:11`)

### `BoundingBox`

```python
BoundingBox = Tuple[Vec3, Vec3]  # (min_corner, max_corner)
```

Axis-aligned bounding box returned by `BaseShape.bounding_box()`. The first element is the minimum corner and the second is the maximum. (`litematica/core/types.py:14`)

---

## Class: `BlockState`

**Source:** `litematica/core/types.py:17–62`

A Minecraft block identifier paired with optional state properties. Instances are immutable and hashable, making them safe as dictionary keys and set members — which is critical for `BuildContext.blocks`.

### Class signature

```python
class BlockState:
    __slots__ = ("id", "properties")
    id: str
    properties: Tuple[Tuple[str, str], ...]

    def __init__(self, id: str, **properties: object) -> None: ...
```

Properties are normalised to a **sorted tuple of `(key, str_value)` pairs** at construction time (`litematica/core/types.py:36–38`). This means two `BlockState` instances built with the same logical properties but in different keyword-argument order compare equal and hash identically.

### Methods

#### `with_properties(**kwargs: object) -> BlockState`

Returns a **new** `BlockState` with the current properties merged with `kwargs`. Existing properties not named in `kwargs` are preserved. The original instance is unchanged (value-object semantics).

```python
from litematica.core.types import BlockState

stair = BlockState("minecraft:oak_stairs", facing="north", half="bottom")
rotated = stair.with_properties(facing="east")
# stair.properties still contains facing=north
# rotated.properties contains facing=east, half=bottom
```

Source: `litematica/core/types.py:40–44`

#### `to_litemapy_kwargs() -> dict`

Returns properties as a plain `dict[str, str]` suitable for passing directly to `litemapy.BlockState(**kw)`. Intended for use in the export layer only.

```python
from litematica.core.types import BlockState

bs = BlockState("minecraft:oak_stairs", facing="north", half="bottom")
kw = bs.to_litemapy_kwargs()
# kw == {"facing": "north", "half": "bottom"}
# litemapy_bs = litemapy.BlockState(bs.id, **kw)
```

Source: `litematica/core/types.py:46–48`

### Equality and hashing

`__eq__` compares `id` and `properties` tuples. `__hash__` hashes the same pair. Because properties are stored sorted, order-independent comparison is guaranteed. (`litematica/core/types.py:50–56`)

### `__repr__`

```
BlockState('minecraft:oak_stairs', facing='north', half='bottom')
BlockState('minecraft:stone')   # no properties → compact form
```

---

## Constant: `AIR`

```python
AIR = BlockState("minecraft:air")
```

The canonical air block singleton (`litematica/core/types.py:66`). Used as the sentinel for "no block here" throughout `BuildContext` and the component layer. Comparing a placed block's `id` against `AIR.id` is the idiomatic empty-position check.

---

## Type alias: `BlockLike`

```python
BlockLike = Union[str, BlockState]
```

Accepted wherever a block may be specified (`litematica/core/types.py:70`). Pass a bare string like `"minecraft:stone"` for convenience, or a full `BlockState` for blocks with state properties.

---

## Function: `to_block_state`

```python
def to_block_state(x: BlockLike) -> BlockState: ...
```

**Source:** `litematica/core/types.py:73–77`

Coerces `BlockLike` to `BlockState`. If `x` is already a `BlockState`, it is returned unchanged. If `x` is a string, a no-property `BlockState` is constructed. This function is called at every boundary where user-supplied blocks enter the framework (material palette construction, `BuildContext.set`, etc.).

```python
from litematica.core.types import to_block_state, BlockState

# From string
bs = to_block_state("minecraft:stone")
assert bs == BlockState("minecraft:stone")

# Pass-through
original = BlockState("minecraft:oak_stairs", facing="east")
same = to_block_state(original)
assert same is original  # identity preserved
```

---

## Design Notes

**Immutability contract.** `BlockState` uses `__slots__` but does not enforce immutability via `frozen=True` (it is not a dataclass). The convention is to treat instances as immutable; `with_properties` provides the only supported mutation path and always returns a new object.

**String normalisation.** All property values are coerced to `str` in `__init__` (`litematica/core/types.py:37`). This prevents integer values like `age=3` from accidentally producing `BlockState` instances with mixed value types that would fail equality checks.

**litemapy compatibility.** The constructor signature `BlockState(id, **properties)` deliberately mirrors `litemapy.BlockState`. The export layer uses `to_litemapy_kwargs()` to bridge the two types rather than subclassing, keeping a clean separation between the framework's internal model and the file-format library.

---

## Cross-references

- [shape.md](./shape.md) — `bounding_box()` returns `BoundingBox`; `voxelize()` yields `Vec3Int`
- [material.md](./material.md) — `select_block()` returns `BlockState`; palette entries are `BlockLike`
- [component.md](./component.md) — `BuildContext.blocks: Dict[Vec3Int, BlockState]`; `BuildContext.set()` accepts `BlockLike`
