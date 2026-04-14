# `Scene` — API Reference

> **Diataxis type:** Reference

**Source:** `litematica/scene/scene.py`

`Scene` is the central aggregation type. It holds an ordered list of `Component`s,
runs them through the multi-pass voxelization loop, and delegates file I/O to the
serialization and export modules.

---

## Class Signature

```python
@dataclass
class Scene:
    name: str = "Untitled Scene"
    author: str = "LitematicaFramework"
    description: str = ""
    seed: int | None = None
    components: List[Component] = field(default_factory=list)
    _voxel_cache: Dict[Vec3Int, BlockState] | None  # init=False, not in repr
```

**Source:** `litematica/scene/scene.py:32-51`

### Attributes

| Attribute | Type | Description |
|---|---|---|
| `name` | `str` | Scene name embedded in the exported `.litematic` file's metadata. |
| `author` | `str` | Author string embedded in the schematic. Defaults to `"LitematicaFramework"`. |
| `description` | `str` | Optional free-text description embedded in the schematic. |
| `seed` | `int \| None` | If set, seeds the `random.Random` instance passed to every component via `BuildContext`. Guarantees reproducible material selection for weighted/random materials. |
| `components` | `List[Component]` | Ordered list of components. Mutate via `add_component()`, not directly, to keep the cache coherent. |
| `_voxel_cache` | `Dict[Vec3Int, BlockState] \| None` | Private. Holds the result of the most recent `voxelize()` call. `None` means stale. |

---

## Properties

### `elements`

```python
@property
def elements(self) -> List[ShapeComponent]:
```

Returns a filtered view of `components` containing only `ShapeComponent` instances.
This property exists for backward compatibility: serialization code and older call
sites used `scene.elements` before the multi-component model was introduced.

**Source:** `litematica/scene/scene.py:58-61`

**Note:** The list is freshly constructed on each access. It is not a live view.

---

## Mutation Methods

### `add()`

```python
def add(
    self,
    shape: BaseShape,
    material: Material,
    transform: Transform | None = None,
    shell_thickness: float = 0.0,
    name: str = "",
) -> Self:
```

Convenience method. Constructs a `ShapeComponent` from the given arguments and
appends it via `add_component()`. Returns `self` for method chaining.

**Source:** `litematica/scene/scene.py:67-83`

**Parameters:**

| Parameter | Default | Description |
|---|---|---|
| `shape` | required | Any `BaseShape` subclass (Box, Sphere, Torus, etc.). |
| `material` | required | A `Material` instance — use `get_preset(name)` for named presets. |
| `transform` | `None` | If `None`, `Transform.identity()` is used (no rotation or translation). |
| `shell_thickness` | `0.0` | `0.0` = solid fill. Positive values produce a hollow shell of that thickness in blocks. |
| `name` | `""` | Optional label for debugging and serialization. |

**Example:**

```python
from litematica.scene.scene import Scene
from litematica.shapes import Sphere
from litematica.materials import get_preset

scene = Scene(name="My Build", author="Alice", seed=42)
scene.add(Sphere(radius=10.0), get_preset("stone"), shell_thickness=2.0)
scene.add(Sphere(radius=4.0), get_preset("glowstone"))
```

---

### `add_element()`

```python
def add_element(self, element: ShapeComponent) -> Self:
```

Legacy alias for `add_component(element)`. Accepts a pre-constructed
`ShapeComponent`. Prefer `add_component()` for new code.

**Source:** `litematica/scene/scene.py:85-87`

---

### `add_component()`

```python
def add_component(self, component: Component) -> Self:
```

Appends any `Component` subclass to `self.components` and **invalidates
`_voxel_cache`** by setting it to `None`. Returns `self` for chaining.

**Source:** `litematica/scene/scene.py:89-93`

**Cache invalidation rule:** Every call to `add_component()` — regardless of what the
component does — resets the cache. This is conservative but safe: the cache is
re-computed on the next `voxelize()` call.

**Example — using a `FunctionComponent`:**

```python
from litematica.core.component import FunctionComponent

def place_beacon(ctx):
    ctx.set((0, 0, 0), "minecraft:beacon")

scene.add_component(FunctionComponent(fn=place_beacon, name="beacon"))
```

---

## Build Methods

### `voxelize()`

```python
def voxelize(self) -> Dict[Vec3Int, BlockState]:
```

Runs all components in pass order and returns the final block dictionary.
Results are cached in `_voxel_cache`.

**Source:** `litematica/scene/scene.py:99-125`

**Algorithm:**

1. Return `_voxel_cache` immediately if it is not `None`.
2. Create a `BuildContext` seeded with `random.Random(self.seed)`.
3. Collect the union of all pass indices declared by all components: `sorted({p for c in components for p in c.passes})`.
4. For each pass index in ascending order:
   - Set `ctx.pass_index = pass_index`.
   - Call `component.build(ctx)` for every component that declares this pass index.
5. Store `ctx.blocks` in `_voxel_cache` and return it.

**Sequence diagram:**

```mermaid
sequenceDiagram
    participant Caller
    participant Scene
    participant BuildContext as BuildContext\n(shared)
    participant C0 as Component(pass=0)
    participant C1 as Component(pass=1)

    Caller->>Scene: voxelize()
    Scene->>Scene: _voxel_cache is None?
    Scene->>BuildContext: BuildContext(rng=Random(seed))
    Note over Scene: pass_index = 0
    Scene->>BuildContext: ctx.pass_index = 0
    Scene->>C0: build(ctx)
    C0->>BuildContext: ctx.set(pos, block) [many calls]
    Note over Scene: pass_index = 1
    Scene->>BuildContext: ctx.pass_index = 1
    Scene->>C1: build(ctx)
    C1->>BuildContext: ctx.get(pos) — reads pass-0 output
    C1->>BuildContext: ctx.set(pos, updated_block)
    Scene->>Scene: _voxel_cache = ctx.blocks
    Scene-->>Caller: Dict[Vec3Int, BlockState]
```

_Pass-1 components can read what pass-0 placed because both passes share the same
`BuildContext.blocks` dict. Evidence: `litematica/scene/scene.py:111-125`,
`litematica/core/component.py:89-109`._

**Edge cases:**

- **Empty scene:** Returns `{}`. No error.
- **Single-pass scene:** The `all_passes` list contains only `[0]`. The loop runs once.
- **Component registered for multiple passes:** `build()` is called once per pass it
  declares. The component is responsible for branching on `ctx.pass_index` if its
  behaviour differs between passes.
- **Seed reproducibility:** `None` seed means `random.Random()` with no seed — output
  will vary between runs when weighted materials are used.

---

### `compute_bounds()`

```python
def compute_bounds(self) -> Tuple[Vec3Int, Vec3Int]:
```

Returns the axis-aligned bounding box `(min_corner, max_corner)` of all placed blocks.
Calls `voxelize()` internally (result is cached, so the call is cheap if blocks are
already computed).

**Source:** `litematica/scene/scene.py:127-137`

Returns `((0, 0, 0), (0, 0, 0))` for an empty scene.

---

## I/O Methods

All I/O methods are thin delegates to the serialization and export modules. They are
defined on `Scene` for ergonomics; the real logic lives elsewhere.

### `save_litematic(path)`

```python
def save_litematic(self, path: str) -> None:
```

Voxelizes the scene (cached) and writes a `.litematic` file to `path`.
Delegates to `litematica.export.litematic.export_scene(self, path)`.

**Source:** `litematica/scene/scene.py:143-146`

Raises `ValueError` if the scene generates no blocks.
Raises `SystemExit` if `litemapy` is not installed.

```python
scene.save_litematic("output/my_build.litematic")
```

---

### `save_yaml(path)` / `save_json(path)`

```python
def save_yaml(self, path: str) -> None:
def save_json(self, path: str) -> None:
```

Serialize the scene definition to YAML or JSON. Only `ShapeComponent`s and components
registered in `COMPONENT_REGISTRY` are persisted. See
[serialization.md](./serialization.md) for what gets dropped.

**Source:** `litematica/scene/scene.py:148-156`

`save_yaml` raises `ImportError` if `pyyaml` is not installed.

---

### `load_yaml(path)` / `load_json(path)`

```python
@classmethod
def load_yaml(cls, path: str) -> "Scene":

@classmethod
def load_json(cls, path: str) -> "Scene":
```

Reconstruct a `Scene` from a YAML or JSON file. The class methods call
`load_scene_yaml` / `load_scene_json` in the serialization module.

**Source:** `litematica/scene/scene.py:158-168`

```python
scene = Scene.load_yaml("examples/scenes/medieval/tower.yaml")
scene.save_litematic("output/tower.litematic")
```

---

## Type Aliases

`SceneElement = ShapeComponent` (`litematica/scene/scene.py:29`) — backward-compatible
alias. Old code that creates `SceneElement(shape=..., material=...)` continues to work
unchanged.

---

## Gotchas

- **Direct mutation of `components`** bypasses cache invalidation. Always use
  `add_component()` or `add()` to append new components.
- **`elements` is a `ShapeComponent`-only view.** Components added via
  `add_component(FunctionComponent(...))` do not appear in `scene.elements` and will
  not be serialized to YAML/JSON via the standard serialization path unless they are
  in `COMPONENT_REGISTRY`.
- **`seed=None` is non-deterministic.** Supply an explicit integer seed for builds
  that must reproduce identically across machines or CI runs.
