# Preview — API Reference

> **Diataxis:** Reference + How-to

## Overview

The `litematica.preview` package provides headless PNG rendering for voxelised scenes without requiring a running Minecraft client. It produces two projection styles:

- **Top-down** (`render_top_down`) — plan view showing the highest block in each X/Z column.
- **Isometric** (`render_isometric`) — painter's-algorithm projection showing depth and height.

Both functions accept either a `Scene` object or a pre-computed `Dict[Vec3Int, BlockState]`, and delegate colour lookup to `BLOCK_PALETTE` / `color_for_block`.

**Pillow dependency:** Rendering requires Pillow. The module imports it lazily so it can be imported without Pillow installed; the functions raise an informative `ImportError` at call time if Pillow is absent.

```
pip install 'litematica-framework[preview]'
```

Source: `litematica/preview/render.py:1-10`

---

## Public API

### `render_top_down`

```python
# litematica/preview/render.py:50-103
def render_top_down(
    scene_or_blocks: Scene | Dict[Vec3Int, BlockState],
    output_path: str,
    scale: int = 4,
) -> None:
```

Renders a top-down plan view PNG.

**Algorithm:**

1. Coerce input: if a `Scene`, call `scene.voxelize()` to obtain a block map.
2. Compute tight AABB over all block positions.
3. For each `(x, z)` column, find the highest non-air block (`_is_air` checks for `minecraft:air`, `minecraft:cave_air`, `minecraft:void_air`).
4. Draw each block as a `scale × scale` solid rectangle using its palette colour.
5. Background colour is sky blue `(135, 206, 235)`.
6. Save as PNG to `output_path`.

**Parameters:**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `scene_or_blocks` | `Scene` or `BlockMap` | required | Source data |
| `output_path` | `str` | required | Destination file path |
| `scale` | `int` | `4` | Pixel size of each block cell |

**Output dimensions:** `(max_x - min_x + 1) * scale` wide by `(max_z - min_z + 1) * scale` tall.

Source: `litematica/preview/render.py:50-103`

### `render_isometric`

```python
# litematica/preview/render.py:106-196
def render_isometric(
    scene_or_blocks: Scene | Dict[Vec3Int, BlockState],
    output_path: str,
    scale: int = 4,
) -> None:
```

Renders a simple isometric PNG.

**Algorithm:**

1. Coerce input and filter air blocks.
2. Sort surviving blocks by painter's depth key `x + z - y` ascending (back-to-front).
3. For each block, apply the iso projection:
   - `screen_x = offset_x + (x - min_x - (z - min_z)) * scale`
   - `screen_y = offset_y + ((x - min_x + z - min_z) // 2 - (y - min_y)) * scale`
4. Draw three faces: top (full colour), right face (darkened by 40), left face (darkened by 70).

**Parameters:** Same as `render_top_down`.

**Limitations:** This is a painter's algorithm implementation. Overlapping blocks at the same depth key may exhibit minor z-fighting artefacts in complex structures.

Source: `litematica/preview/render.py:106-196`

---

## Usage Examples

```python
from litematica.templates.farms.cactus_channel import CactusFarm
from litematica.preview import render_top_down, render_isometric

farm = CactusFarm(mode="channel", width=20, depth=20, layers=1, output_name="preview_farm")
scene = farm.build()

# Top-down plan at 4px per block
render_top_down(scene, "/tmp/farm_top.png", scale=4)

# Isometric view at 3px per block step
render_isometric(scene, "/tmp/farm_iso.png", scale=3)

# Pass a pre-voxelised block map directly (avoids double voxelisation)
blocks = scene.voxelize()
render_top_down(blocks, "/tmp/farm_top_precomputed.png")
```

---

## `BLOCK_PALETTE`

```python
# litematica/preview/palette.py:10-218
BLOCK_PALETTE: dict[str, tuple[int, int, int]]
```

A `dict` mapping Minecraft block IDs to approximate RGB tuples representing the block's top-face colour in Minecraft's texture atlas. Contains approximately 160 entries covering:

- Air / void (rendered as sky blue)
- Stone family (cobblestone, stone bricks, variants)
- Dirt / grass / nature
- Sand / gravel / desert
- Wood (11 plank species, 6 log species, 9 leaf species)
- Glass and glass pane
- Wool (16 colours)
- Concrete (16 colours)
- Terracotta (6 colours)
- Ores and metal blocks
- Functional blocks (chest, hopper, composter, furnace, piston, etc.)
- Light sources (torch, lantern, glowstone, sea lantern, etc.)
- Water and lava
- Nether blocks
- End blocks
- Cactus, bamboo, ice, snow, rails, redstone

Source: `litematica/preview/palette.py:10-218`

### `DEFAULT_COLOR`

```python
# litematica/preview/palette.py:221
DEFAULT_COLOR: tuple[int, int, int] = (200, 0, 200)   # bright magenta
```

Bright magenta is used for any block not present in `BLOCK_PALETTE`. This makes unmapped blocks immediately visible in rendered output.

### `color_for_block`

```python
# litematica/preview/palette.py:224-226
def color_for_block(block_id: str) -> tuple[int, int, int]:
    """Return the RGB colour for block_id, or DEFAULT_COLOR if unknown."""
    return BLOCK_PALETTE.get(block_id, DEFAULT_COLOR)
```

---

## Extending the Palette

To add entries for blocks not in the default palette, update `BLOCK_PALETTE` before calling render functions. Changes apply to all subsequent render calls in the same process.

```python
from litematica.preview.palette import BLOCK_PALETTE

# Add a custom modded block
BLOCK_PALETTE["mymod:custom_ore"] = (180, 120, 40)   # approximate orange-brown

# Add missing vanilla blocks
BLOCK_PALETTE["minecraft:tuff_bricks"] = (105, 105, 110)
BLOCK_PALETTE["minecraft:chiseled_tuff"] = (108, 108, 112)
```

If the magenta `DEFAULT_COLOR` appears in your renders, it indicates a block ID that is not in the palette. Identify it by inspecting the voxelised block map:

```python
from litematica.preview.palette import BLOCK_PALETTE, DEFAULT_COLOR

blocks = scene.voxelize()
unmapped = {
    blk.id
    for blk in blocks.values()
    if blk.id not in BLOCK_PALETTE
}
print("Unmapped block IDs:", sorted(unmapped))
```

---

## Installing Pillow

Preview rendering requires Pillow. The optional extra installs it alongside the framework:

```bash
pip install 'litematica-framework[preview]'
# or with uv:
uv pip install 'litematica-framework[preview]'
```

If Pillow is absent, importing `render_top_down` or `render_isometric` succeeds but calling either function raises:

```
ImportError: Preview rendering requires Pillow.
Install with: pip install 'litematica-framework[preview]'
```

Source: `litematica/preview/render.py:22-25`

---

## Cross-references

- Scene voxelisation — see [`docs/api/scene/scene.md`](../scene/scene.md)
- `BlockState` and `Vec3Int` types — see [`docs/api/core/types.md`](../core/types.md)
- Analysis (light levels) — see [`docs/api/analysis/lighting.md`](../analysis/lighting.md)
