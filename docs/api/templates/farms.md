# Farm Templates — API Reference

> **Diataxis:** Reference + Explanation

## Overview

The `litematica.templates.farms` package provides functional Minecraft farm generators built entirely on the framework's `Component` / `BuildContext` pipeline. Farms produce valid `Scene` objects ready for `.litematic` export and in-game placement.

Currently implemented: `CactusFarm` (cactus bonemeal farm, two collection modes).

Source: `litematica/templates/farms/__init__.py`

---

## `CactusFarm`

### Purpose

Generates a stepped east-cascade cactus bonemeal farm. Cactus plants grow, break against adjacent glass panes, drop as items, and flow via water cascades into a hopper collection system that feeds a composter and chest.

### Module

```python
from litematica.templates.farms.cactus_channel import CactusFarm
```

Source: `litematica/templates/farms/cactus_channel.py`

---

### Constructor

```python
# litematica/templates/farms/cactus_channel.py:73-94
class CactusFarm(TemplateBuilder):
    def __init__(
        self,
        mode: str,       # "channel" or "split"
        width: int,      # interior X size (>= 5)
        depth: int,      # interior Z size (>= 5)
        layers: int,     # stacked cactus layers (>= 1)
        output_name: str,
    ) -> None:
```

| Parameter | Type | Constraint | Description |
|---|---|---|---|
| `mode` | `str` | `"channel"` or `"split"` | Collection topology (see below) |
| `width` | `int` | `>= 5` | Interior X blocks (cactus grow area) |
| `depth` | `int` | `>= 5` | Interior Z blocks |
| `layers` | `int` | `>= 1` | Number of stacked cactus tiers |
| `output_name` | `str` | — | Base filename for `.litematic` export |

### Computed Attributes

After construction the following attributes are available without calling `build()`:

| Attribute | Expression | Meaning |
|---|---|---|
| `n_tiers` | `ceil(width / 7)` | Number of east-step cascade tiers |
| `max_offset` | `n_tiers - 1` | Maximum Y drop across cascade |
| `total_x` | `width + 3` | Full structure width (includes hopper col + east wall) |
| `total_z` | `depth + 2` | Full structure depth (includes N/S walls) |
| `total_y` | computed | Full structure height (depends on layers) |

Source: `litematica/templates/farms/cactus_channel.py:96-108`

---

### Collection Modes

#### `channel` mode

A single hopper chain runs along the east wall from `z=1` to `z=depth`, flowing south. All items collect at the SE corner: one composter at `(col, cy, depth)` feeds one chest at `(col+1, oy, depth)`.

```
z=1  →  →  →  →  [composter]
                  [chest]
z=depth
```

Source: `litematica/templates/farms/cactus_components.py:178-193`

#### `split` mode

The hopper chain splits at the Z midpoint (`depth // 2`). The north half flows south; the south half flows north. Both meet at the centre, producing two composters and a double chest.

```
z=1      → → → [composter][chest]
                ↓         ↓
z=depth  ← ← ← [composter][chest]
```

Source: `litematica/templates/farms/cactus_components.py:196-221`

**When to use split:** Large farms with `depth >= 20` benefit from the split mode because hopper throughput is higher when no hopper chain exceeds ~20 items/second. For smaller farms, channel mode is simpler to inspect and troubleshoot in-game.

---

### Y Layout

The farm stacks its functional sections vertically using precise Y arithmetic, mirrored in the `LayerStack` DSL. For a single layer (`layers=1`):

```
Y = 0              empty (access space below chest)
Y = 1              empty
Y = 2              chest + output hopper
Y = 3              composter
Y = 4              hopper chain row / tier-6 structural block
Y = 5..5+max_offset   water cascade (east-descending tiers)
Y = y_cf           cobblestone pedestal row
Y = y_cf+1         sand row
Y = y_cf+2         cactus row
Y = y_pane         glass pane row
```

Where:
- `BASE_WATER_Y = 5` (`litematica/templates/farms/cactus_channel.py:49`)
- `y_cf = BASE_WATER_Y + max_offset + 1`
- `y_pane = y_cf + 3`

For `layers > 1`, each additional layer occupies `stride = max_offset + 6` Y levels above the first, sharing the same collection subsystem at the bottom.

Source: `litematica/templates/farms/cactus_channel.py:55-108`

---

### Output Dimensions

| Dimension | Formula |
|---|---|
| X (width) | `width + 3` |
| Z (depth) | `depth + 2` |
| Y (height) | `y_pane_0 + 1 + (layers - 1) * stride` |

For a default 45×45 single-layer farm: `48W × 47L × 13H` (exact Y depends on tier count from `width`).

---

### `build()` Sequence

```mermaid
sequenceDiagram
    participant CF as CactusFarm.build()
    participant SC as Scene
    participant CCF as CobbleCascadeFloor
    participant WSL as WaterSourceLine
    participant CP as CactusPedestals
    participant GPC as GlassPaneCheckerboard
    participant HC as HopperChain (channel/split)
    participant CSR as ChannelSignRow (layers > 1)
    participant PW as PerimeterWalls
    participant PT as PerimeterTorches
    participant IT as InteriorTorches

    CF->>SC: Scene(name, author, description)

    loop for each layer_index in range(layers)
        CF->>SC: add_component(CobbleCascadeFloor)
        CF->>SC: add_component(WaterSourceLine)
        CF->>SC: add_component(CactusPedestals)
        CF->>SC: add_component(GlassPaneCheckerboard)
    end

    CF->>SC: add_component(HopperChain[Channel|Split])

    opt layers > 1
        loop for each layer k
            CF->>SC: add_component(ChannelSignRow)
        end
    end

    CF->>SC: add_component(PerimeterWalls)
    CF->>SC: add_component(PerimeterTorches)
    CF->>SC: add_component(InteriorTorches)

    CF-->>CF: return scene

    Note over SC,IT: Scene.build() runs pass-0 for all components,<br/>then pass-1 (GlassPaneCheckerboard connectivity)
```

*Caption: `CactusFarm.build()` assembles the scene by registering 9–10 component instances in order. `Scene.build()` (called implicitly at export) executes pass-0 for all components before any component's pass-1, ensuring the glass pane connection pass sees the full structural layer.*

Evidence: `litematica/templates/farms/cactus_channel.py:221-336`

---

### `save()` Method

```python
# litematica/templates/farms/cactus_channel.py:341-348
def save(self, output_dir: Path | str | None = None) -> Path:
    """Build the scene and write a .litematic file."""
```

Calls `build()` then `scene.save_litematic(path)`. Returns the written `Path`.

Defaults to `{project_root}/output/` when `output_dir` is `None`.

### `print_stats()` Method

Prints cactus count, throughput estimates (~2.2 cactus/cactus/hr, ~1 bonemeal per 14 cactus), and collection topology.

Source: `litematica/templates/farms/cactus_channel.py:350-374`

---

### CLI Usage

```bash
# channel mode, default 45x45
python -m litematica.templates.farms.cactus_channel --mode channel --width 45 --depth 45

# split mode, 3 stacked layers
python -m litematica.templates.farms.cactus_channel \
    --mode split --width 60 --depth 60 --layers 3 \
    --output my_farm --output-dir /tmp
```

Source: `litematica/templates/farms/cactus_channel.py:377-407`

---

### Programmatic Usage

```python
from litematica.templates.farms.cactus_channel import CactusFarm

# Minimal channel farm
farm = CactusFarm(mode="channel", width=20, depth=20, layers=1, output_name="small_farm")
scene = farm.build()
scene.save_litematic("output/small_farm.litematic")

# Split mode, 2 stacked layers, custom output directory
farm2 = CactusFarm(mode="split", width=45, depth=45, layers=2, output_name="big_farm")
path = farm2.save(output_dir="/tmp/schematics")
farm2.print_stats()
```

---

## `LayerStack` DSL

The `LayerStack` and `Layer` classes in `litematica/templates/farms/layout.py` provide a declarative alternative to manual Y-offset arithmetic. They are consumed by `CactusFarm._build_layout()` but can be used independently in any farm builder.

### `Layer`

```python
# litematica/templates/farms/layout.py:29-52
@dataclass
class Layer:
    name: str
    height: int          # Y blocks per single repetition
    count: int = 1       # how many repetitions
    stride: int = 0      # extra Y gap between repetitions (0 = contiguous)
    min_y: int = 0       # set by LayerStack.add(); do not set manually
```

**Derived properties:**

| Property | Formula | Description |
|---|---|---|
| `total_height` | `height` if `count==1`, else `height + (count-1)*(stride or height)` | Total Y span of all repetitions |
| `max_y` | `min_y + total_height - 1` | World-Y of the topmost block |
| `center_y` | `min_y + total_height // 2` | Vertical centre |

**Method:**

```python
layer.y_for(index: int) -> int
```

Returns the bottom-Y of repetition `index` (0-based). Raises `IndexError` for out-of-range indices.

Source: `litematica/templates/farms/layout.py:59-89`

---

### `LayerStack`

```python
# litematica/templates/farms/layout.py:93-116
@dataclass
class LayerStack:
    base_y: int = 0
```

Layers are added bottom-to-top. The cursor advances automatically so each `add()` call places the new layer immediately above the previous one.

**`add()` method:**

```python
stack.add(
    name: str,     # must be unique within the stack
    height: int,
    count: int = 1,
    stride: int = 0,
) -> Layer
```

Returns the `Layer` object. Raises `ValueError` on duplicate `name`.

**`get()` method:**

```python
stack.get(name: str) -> Layer
```

**`top_y` property:**

Returns world-Y of the topmost occupied block.

Source: `litematica/templates/farms/layout.py:128-186`

---

### LayerStack Example

```python
from litematica.templates.farms.layout import LayerStack

stack = LayerStack(base_y=0)
coll   = stack.add("collection",    height=4)   # Y 0-3
hop    = stack.add("hopper_chain",  height=1)   # Y 4
water  = stack.add("water_cascade", height=3)   # Y 5-7
cacti  = stack.add("cactus_layer",  height=4, count=2, stride=9)

assert coll.min_y  == 0
assert hop.min_y   == 4
assert water.min_y == 5
assert cacti.y_for(0) == 8   # first layer
assert cacti.y_for(1) == 17  # second layer (stride=9 means 8+9)
print(stack.top_y)           # highest Y in the stack
```

---

## Parity System

Cactus and pane positions use a checkerboard parity function to ensure no two cactus plants are adjacent (cactus breaks if touching another block horizontally).

```python
# litematica/templates/farms/cactus_channel.py:201-208
def _is_cactus_pos(self, x: int, z: int) -> bool:
    return self._is_main_interior(x, z) and (x + z) % 2 == 0

def _is_pane_pos(self, x: int, z: int) -> bool:
    return self._is_main_interior(x, z) and (x + z) % 2 == 1
```

These callables are passed as `parity_fn` to `CactusPedestals` and `GlassPaneCheckerboard`, keeping the spatial logic in one place.

---

## Cross-references

- `TemplateBuilder` contract — see [`index.md`](index.md)
- Component-by-component breakdown — see [`cactus_components.md`](cactus_components.md)
- `Component` and `BuildContext` — see [`docs/api/core/component.md`](../core/component.md)
- Scene export — see [`docs/api/scene/scene.md`](../scene/scene.md)
