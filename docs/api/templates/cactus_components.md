# Cactus Farm Components — API Reference

> **Diataxis:** Reference

## Overview

`litematica/templates/farms/cactus_components.py` defines the ten `Component` subclasses that build a cactus bonemeal farm. Each component owns one functional slice of the farm and contributes blocks to a shared `BuildContext` through the multi-pass build system. `CactusFarm` (in `cactus_channel.py`) constructs and registers all ten in the correct order.

All components are `@dataclass` subclasses of `Component` and default to **pass 0** unless noted. Pass-0 components run before any pass-1 component sees the block map.

Source: `litematica/templates/farms/cactus_components.py`

---

## Shared Block Constants

```python
# litematica/templates/farms/cactus_components.py:24-49
COBBLESTONE     = BlockState("minecraft:cobblestone")
SAND            = BlockState("minecraft:sand")
CACTUS          = BlockState("minecraft:cactus", age="0")
WATER           = BlockState("minecraft:water", level="0")
COMPOSTER       = BlockState("minecraft:composter", level="0")
OAK_WALL_SIGN_WEST = BlockState("minecraft:oak_wall_sign", facing="west", waterlogged="false")

CONNECTABLE: Set[str] = {
    "minecraft:glass",
    "minecraft:glass_pane",
    "minecraft:cobblestone",
}
```

Helper functions:

```python
hopper(facing: str) -> BlockState   # facing = output direction
chest(facing: str) -> BlockState    # type="single"
glass_pane(**connections: str) -> BlockState
```

`ParityFn = Callable[[int, int], bool]` — type alias for the checkerboard functions passed from `CactusFarm`.

---

## Component Class Diagram

```mermaid
flowchart TB
    subgraph Framework["Framework"]
        COMP["Component\n(ABC)"]
        CTX["BuildContext"]
    end

    subgraph Cascade["Cascade Layer (per layer_index)"]
        CCF["CobbleCascadeFloor\npass 0"]
        WSL["WaterSourceLine\npass 0"]
    end

    subgraph Growth["Growth Layer (per layer_index)"]
        CP["CactusPedestals\npass 0"]
        GPC["GlassPaneCheckerboard\npass 0 + 1"]
    end

    subgraph Collection["Collection (layer 0 only)"]
        HCC["HopperChainChannel\npass 0"]
        HCS["HopperChainSplit\npass 0"]
    end

    subgraph Signage["Signage (layers > 1)"]
        CSR["ChannelSignRow\npass 0"]
    end

    subgraph Structure["Structure (all layers)"]
        PW["PerimeterWalls\npass 0"]
    end

    subgraph Lighting["Lighting (all layers)"]
        PT["PerimeterTorches\npass 0"]
        IT["InteriorTorches\npass 0"]
    end

    COMP --> CCF & WSL & CP & GPC
    COMP --> HCC & HCS & CSR
    COMP --> PW & PT & IT

    CCF --> CTX
    WSL --> CTX
    CP  --> CTX
    GPC --> CTX
    HCC --> CTX
    HCS --> CTX
    CSR --> CTX
    PW  --> CTX
    PT  --> CTX
    IT  --> CTX
```

*Caption: All ten components inherit from `Component` and write exclusively through `BuildContext`. `GlassPaneCheckerboard` is the only component that participates in both pass 0 and pass 1. `HopperChainChannel` and `HopperChainSplit` are mutually exclusive; exactly one is added per farm instance.*

Evidence: `litematica/templates/farms/cactus_components.py:62-369`

---

## Component Reference

### 1. `CobbleCascadeFloor`

**Pass:** 0 only

Lays the stepped cobblestone floor for one cascade layer. Each group of `tier_size` columns (default 7) drops one block in Y, creating an east-descending staircase. Water released at the west wall cascades east across the steps.

```python
# litematica/templates/farms/cactus_components.py:62-80
@dataclass
class CobbleCascadeFloor(Component):
    width: int          # interior X columns
    depth: int          # interior Z rows
    t6_struct_y: int    # Y of tier-6 structural row (lowest floor level)
    max_offset: int     # number of Y steps = n_tiers - 1
    tier_size: int      # columns per tier (TIER_SIZE = 7)
```

**What it places:** One `minecraft:cobblestone` block per `(x, z)` interior cell, at Y = `t6_struct_y + (max_offset - tier)` where `tier = min(max(0, (x-1)//tier_size), max_offset)`.

**Registers one component per `layer_index`.** `CactusFarm.build()` calls this inside a loop over `range(layers)`.

Source: `litematica/templates/farms/cactus_components.py:62-80`

---

### 2. `WaterSourceLine`

**Pass:** 0 only

Places a single horizontal line of water source blocks at constant Y, spanning `z_min` to `z_max` inclusive at a fixed `x`.

```python
# litematica/templates/farms/cactus_components.py:83-94
@dataclass
class WaterSourceLine(Component):
    x: int
    y: int
    z_min: int
    z_max: int
```

**What it places:** `minecraft:water` (level=0, i.e. source) at `(x, y, z)` for all z in `[z_min, z_max]`.

**In the farm:** placed at `x=1` (west column), `y=tier0_water_y`. Because the cascade floor drops to the east, water placed at the west wall flows across each tier and falls to the next step.

Source: `litematica/templates/farms/cactus_components.py:83-94`

---

### 3. `CactusPedestals`

**Pass:** 0 only

Builds the three-block vertical stack (cobblestone base, sand, cactus) at every cell where `parity_fn(x, z)` returns `True`. The parity function implements the checkerboard constraint that prevents adjacent cactus plants from destroying each other.

```python
# litematica/templates/farms/cactus_components.py:103-119
@dataclass
class CactusPedestals(Component):
    width: int
    depth: int
    y_cf: int          # Y of cobblestone base
    parity_fn: ParityFn
```

**What it places:**

| Offset from `y_cf` | Block |
|---|---|
| 0 | `minecraft:cobblestone` |
| +1 | `minecraft:sand` |
| +2 | `minecraft:cactus` (age=0) |

**Why sand?** Cactus can only be placed on sand or red sand in vanilla Minecraft. The cobblestone base provides a solid foundation for water item collection beneath the pedestal row.

Source: `litematica/templates/farms/cactus_components.py:103-119`

---

### 4. `GlassPaneCheckerboard`

**Pass:** 0 and 1

This is the only dual-pass component. Glass panes placed next to cactus cause the cactus to break and drop as items when it grows. The checkerboard layout (panes at odd `(x+z)`, cactus at even `(x+z)`) ensures every cactus is surrounded by panes on all four sides.

```python
# litematica/templates/farms/cactus_components.py:123-169
@dataclass
class GlassPaneCheckerboard(Component):
    width: int
    depth: int
    y_pane: int
    parity_fn: ParityFn
```

**Pass 0 behaviour:** Places glass panes at all `parity_fn(x, z) == True` positions with no connection properties set. Stores position list in `ctx.metadata` under a per-instance key.

**Pass 1 behaviour:** Reads the stored positions, queries `ctx.is_connectable(pos, CONNECTABLE)` for all four cardinal directions, then re-emits each pane with `north/south/east/west` connection properties set correctly based on adjacent block IDs.

```python
# Connection query:
conns = ctx.is_connectable(pos, {"minecraft:glass", "minecraft:glass_pane", "minecraft:cobblestone"})
ctx.set(pos, glass_pane(north="true" if conns["north"] else "false", ...))
```

**Why two passes?** Connection state of a glass pane depends on what is adjacent. Because some neighbors may be placed by later pass-0 components, computing connections in pass 0 would give incomplete results. Pass 1 runs after all structural blocks exist.

Source: `litematica/templates/farms/cactus_components.py:123-169`

---

### 5. `HopperChainChannel`

**Pass:** 0 only

Places the hopper chain for **channel mode**: hoppers facing south from `z=1` to `z=depth-1`, a final hopper facing down at `z=depth`, then a composter and a chest at the SE corner.

```python
# litematica/templates/farms/cactus_components.py:178-193
@dataclass
class HopperChainChannel(Component):
    col: int    # X column of hopper chain (= width + 1)
    hy: int     # Y of hopper row
    cy: int     # Y of composter (hy - 1)
    oy: int     # Y of output hopper / chest (hy - 2)
    depth: int
```

**What it places:**

| Position | Block |
|---|---|
| `(col, hy, z)` for z in 1..depth-1 | `hopper(facing="south")` |
| `(col, hy, depth)` | `hopper(facing="down")` |
| `(col, cy, depth)` | `minecraft:composter` (level=0) |
| `(col, oy, depth)` | `hopper(facing="east")` |
| `(col+1, oy, depth)` | `chest(facing="east")` |

Source: `litematica/templates/farms/cactus_components.py:178-193`

---

### 6. `HopperChainSplit`

**Pass:** 0 only

Places the hopper chain for **split mode**: two chains meeting at the Z midpoint (`depth // 2`), each with its own composter and chest.

```python
# litematica/templates/farms/cactus_components.py:197-221
@dataclass
class HopperChainSplit(Component):
    col: int
    hy: int
    cy: int
    oy: int
    depth: int
```

**What it places:**

- North chain: hoppers facing south from `z=1` to `z=mid_n-1`; hopper facing down at `z=mid_n`.
- South chain: hoppers facing north from `z=mid_s+1` to `z=depth`; hopper facing down at `z=mid_s`.
- Two composters at `(col, cy, mid_n)` and `(col, cy, mid_s)`.
- Two output hoppers facing east and two chests at `(col+1, oy, mid_n/mid_s)`.

`mid_n = depth // 2`, `mid_s = mid_n + 1`

Source: `litematica/templates/farms/cactus_components.py:197-221`

---

### 7. `ChannelSignRow`

**Pass:** 0 only

Caps the hopper column at a given Y with a full row of oak wall signs. Placed only when `layers > 1`. Signs act as water stoppers: water flowing down the hopper column between layers is blocked by signs, preventing it from flooding the collection area below.

```python
# litematica/templates/farms/cactus_components.py:225-234
@dataclass
class ChannelSignRow(Component):
    col: int       # X of hopper column
    y_water: int   # Y at which signs are placed (= t6_water_k for each layer)
    depth: int
```

**What it places:** `minecraft:oak_wall_sign` (facing=west, waterlogged=false) at `(col, y_water, z)` for z in 1..depth.

**Registration:** One instance per layer (including layer 0 when `layers > 1`).

Source: `litematica/templates/farms/cactus_components.py:225-234`

---

### 8. `PerimeterWalls`

**Pass:** 0 only

Constructs the four outer walls of the farm across all layers with stepped heights that match the cascade floor profile. Handles the east wall (solid), west wall (per-layer), and north/south walls (stepped per tier). Also fills the hopper column wall cells so water cannot escape between layers.

```python
# litematica/templates/farms/cactus_components.py:244-299
@dataclass
class PerimeterWalls(Component):
    width: int
    depth: int
    total_x: int
    total_z: int
    layers: int
    max_offset: int
    tier_size: int
    base_water_y: int
    stride: int
    chest_zs: Set[int]    # Z positions where the east wall is open for chest access
    chest_y: int          # Y at which the chest opening is
```

**What it places:**

- **East wall** (`x = total_x - 1`): Solid cobblestone from `chest_y` to the top pane Y, except at chest positions (`y == chest_y and z in chest_zs`).
- **West wall** (`x = 0`): Per-layer, from tier-0 water Y to pane Y.
- **North wall** (`z = 0`) and **south wall** (`z = total_z - 1`): Stepped height per tier (higher on the west/low side, lower on the east/high side).
- **Hopper column infill** at `x = col` on `z = 0` and `z = total_z - 1` to seal between-layer gaps.

Source: `litematica/templates/farms/cactus_components.py:244-299`

---

### 9. `PerimeterTorches`

**Pass:** 0 only

Places wall torches on the inner faces of the perimeter walls at the pane Y level for each layer, spaced every `torch_step` blocks (default 7). Prevents hostile mob spawning on the walls.

```python
# litematica/templates/farms/cactus_components.py:303-328
@dataclass
class PerimeterTorches(Component):
    width: int
    depth: int
    layers: int
    max_offset: int
    base_water_y: int
    stride: int
    torch_step: int    # spacing along wall (TORCH_STEP = 7)
```

**What it places:**

| Wall | Block | Facing |
|---|---|---|
| West inner face | `minecraft:wall_torch` | `facing="east"` |
| East inner face | `minecraft:wall_torch` | `facing="west"` |
| North inner face | `minecraft:wall_torch` | `facing="south"` |
| South inner face | `minecraft:wall_torch` | `facing="north"` |

All placed at `y = y_pane` for each layer.

Source: `litematica/templates/farms/cactus_components.py:303-328`

---

### 10. `InteriorTorches`

**Pass:** 0 only

Places `minecraft:wall_torch` inside the farm at the pedestal Y level, mounted on the side of pane-parity cells adjacent to cactus-parity cells. Interior torches suppress mob spawning in the body of the farm without obstructing the cactus growth area.

```python
# litematica/templates/farms/cactus_components.py:332-369
@dataclass
class InteriorTorches(Component):
    width: int
    depth: int
    layers: int
    max_offset: int
    base_water_y: int
    stride: int
    torch_step: int            # spacing (INTERIOR_TORCH_STEP = 6)
    cactus_parity_fn: ParityFn
    pane_parity_fn: ParityFn
```

**Placement logic:** At each `(x_base, z_base)` on the `torch_step` grid, the component finds a pane cell adjacent to a cactus cell. The torch faces the direction of the adjacent cactus pedestal.

**Facing table:** The torch `facing` property is the cardinal direction pointing toward the cactus pedestal:

```python
face_of_delta = {
    (1, 0): "west",   # cactus is east → torch faces west (away from wall)
    (-1, 0): "east",
    (0, 1): "north",
    (0, -1): "south",
}
```

Note: `facing` on `wall_torch` is the direction the torch body points away from the wall (i.e. the face of the block the torch attaches to is opposite to `facing`).

Source: `litematica/templates/farms/cactus_components.py:332-369`

---

## Summary Table

| # | Component | Pass(es) | What it places | Per layer? |
|---|---|---|---|---|
| 1 | `CobbleCascadeFloor` | 0 | Stepped cobblestone floor | Yes |
| 2 | `WaterSourceLine` | 0 | Water source line at west wall | Yes |
| 3 | `CactusPedestals` | 0 | Cobble + sand + cactus stacks | Yes |
| 4 | `GlassPaneCheckerboard` | **0 + 1** | Glass panes with connection state | Yes |
| 5 | `HopperChainChannel` | 0 | South-flowing hopper chain + composter + chest | No (layer 0) |
| 6 | `HopperChainSplit` | 0 | Split hopper chains + 2 composters + 2 chests | No (layer 0) |
| 7 | `ChannelSignRow` | 0 | Water-blocking wall signs on hopper column | Per layer (if layers > 1) |
| 8 | `PerimeterWalls` | 0 | Four stepped outer walls | No (spans all layers) |
| 9 | `PerimeterTorches` | 0 | Wall torches on perimeter walls | No (one component, iterates layers internally) |
| 10 | `InteriorTorches` | 0 | Interior wall torches on pedestals | No (iterates layers internally) |

Note: `HopperChainChannel` and `HopperChainSplit` are mutually exclusive. Exactly one is added per `CactusFarm` instance.

---

## Cross-references

- Farm orchestrator (`CactusFarm`) — see [`farms.md`](farms.md)
- `Component` and `BuildContext` — see [`docs/api/core/component.md`](../core/component.md)
- `TemplateBuilder` contract — see [`index.md`](index.md)
- Scene assembly — see [`docs/api/scene/scene.md`](../scene/scene.md)
