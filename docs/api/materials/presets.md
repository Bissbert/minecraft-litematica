# Material Presets — API Reference

> **Diataxis:** Reference

## Overview

`PRESETS` is a `dict[str, WeightedBlockMaterial]` built at module import time from `_PRESET_DEFINITIONS` in `litematica/materials/presets.py`. Each entry wraps a list of `(block_id, weight)` pairs into a `WeightedBlockMaterial` that randomly samples blocks according to their normalised weights on every `select_block` call.

Source: `litematica/materials/presets.py:428-435`

---

## Functions

### `get_preset(name: str) -> WeightedBlockMaterial`

```python
# litematica/materials/presets.py:451-473
def get_preset(name: str) -> WeightedBlockMaterial:
    """
    Get a preset material by name.

    Args:
        name: Preset name (case-insensitive, spaces/dashes allowed).

    Returns:
        WeightedBlockMaterial instance.

    Raises:
        KeyError: If preset not found.
    """
```

Name normalisation is applied automatically: spaces and dashes become underscores, the string is lowercased. `"Desert Sandstone"`, `"desert-sandstone"`, and `"desert_sandstone"` all resolve to the same preset.

```python
from litematica.materials import get_preset

mat = get_preset("eroded_city")
block = mat.select_block(position=(0.0, 0.0, 0.0))
print(block.id)   # e.g. "minecraft:mossy_cobblestone"
```

### `list_presets() -> None`

Prints all preset keys and their descriptions to stdout, sorted alphabetically. Useful for interactive exploration.

```python
from litematica.materials import list_presets
list_presets()
# Available texturing presets:
#   ancient_ruins      - Heavily eroded ancient structure reclaimed by time.
#   ...
```

Source: `litematica/materials/presets.py:476-481`

### `normalise_preset_name(name: str) -> str`

```python
from litematica.materials import normalise_preset_name
normalise_preset_name("Dark Castle")  # -> "dark_castle"
```

Source: `litematica/materials/presets.py:438-448`

---

## Preset Catalogue

39 presets are defined across four thematic groups.

### Core / General

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `plain` | cobblestone (1.0) | Placeholder; debugging |
| `natural_stone` | stone, andesite, cobblestone, diorite, granite | Cave interiors, natural cliffs |

### Urban / City

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `normal_city` | stone\_bricks, stone, smooth\_stone, andesite, polished\_andesite | Clean city walls |
| `eroded_city` | stone\_bricks, cracked\_stone\_bricks, cobblestone, mossy variants | Weathered urban districts |
| `ruins` | mossy\_stone\_bricks, mossy\_cobblestone, cracked\_stone\_bricks, cobblestone | Overgrown ruins |
| `natural_green` | moss\_block, mossy\_cobblestone, mossy\_stone\_bricks, stone | Naturalistic stone with moss |
| `industrial` | iron\_block, polished\_andesite, smooth\_stone, light\_gray\_concrete | Metal/concrete industrial |
| `fortress_gray` | stone\_bricks, chiseled\_stone\_bricks, cobblestone, andesite | Medieval fortress walls |

### Desert / Environment

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `desert_sandstone` | sandstone, smooth\_sandstone, cut\_sandstone, chiseled\_sandstone, sand | Desert structures |
| `savanna_outpost` | acacia\_planks, red\_sandstone, terracotta, acacia\_log | Savanna outpost |
| `badlands_mesa` | red\_terracotta, orange\_terracotta, yellow\_terracotta, brown\_terracotta | Mesa strata layers |
| `swamp_murk` | mud\_bricks, moss\_block, mangrove\_log, packed\_mud | Swamp builds |
| `mangrove_wetland` | mangrove\_planks, mangrove\_roots, muddy\_mangrove\_roots, moss\_block | Mangrove interiors |
| `mushroom_isle` | red\_mushroom\_block, brown\_mushroom\_block, mushroom\_stem, mycelium | Mushroom island aesthetic |
| `cherry_grove` | cherry\_planks, pink\_concrete, white\_concrete, cherry\_log | Cherry blossom structures |

### Nether / Underworld

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `nether_ruins` | nether\_bricks, cracked\_nether\_bricks, red\_nether\_bricks, blackstone | Nether fortresses |
| `deep_dark_sculk` | sculk, deepslate\_bricks, sculk\_vein, blackstone | Ancient City / Deep Dark |
| `volcanic_obsidian` | obsidian, basalt, smooth\_basalt, polished\_basalt, blackstone | Volcanic terrain |

### End / Fantasy

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `end_citadel` | purpur\_block, purpur\_pillar, end\_stone\_bricks, end\_stone, end\_rod | End city structures |
| `crystal_spire` | amethyst\_block, budding\_amethyst, calcite, smooth\_basalt, tuff | Crystal caves / geodes |
| `enchanted_tower` | purpur\_block, crying\_obsidian, shroomlight, dark\_prismarine, glowstone | Magic tower exteriors |

### Cold / Ice

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `frozen_spire` | packed\_ice, blue\_ice, snow\_block, white\_concrete, light\_blue\_concrete | Ice towers |

### Architectural Styles

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `dark_castle` | polished\_blackstone\_bricks, cracked\_polished\_blackstone\_bricks, blackstone | Dark fortress |
| `sci_fi_lab` | quartz\_block, smooth\_quartz, light\_gray\_concrete, cyan\_concrete, sea\_lantern | Sci-fi interior |
| `wood_medieval` | oak\_planks, spruce\_planks, dark\_oak\_log, stripped\_oak\_log | Timber frame buildings |
| `modern_minimalist` | white\_concrete, light\_gray\_concrete, gray\_concrete, quartz\_block | Contemporary architecture |
| `oriental_palace` | dark\_oak\_planks, red\_nether\_bricks, spruce\_planks, chiseled\_stone\_bricks | Asian-style buildings |
| `classical_marble` | quartz\_block, smooth\_quartz, quartz\_pillar, calcite, diorite | Greek / Roman temples |
| `steampunk_workshop` | exposed\_copper, weathered\_copper, iron\_block, dark\_oak\_planks | Steampunk / Victorian |

### Aquatic

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `ocean_temple` | prismarine, dark\_prismarine, prismarine\_bricks, sea\_lantern | Ocean monuments |
| `jungle_temple` | mossy\_cobblestone, chiseled\_stone\_bricks, jungle\_planks, vine | Jungle ruins |
| `coral_reef` | tube\_coral\_block, brain\_coral\_block, fire\_coral\_block, horn\_coral\_block | Reef decorations |

### Roofing / Accent

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `warm_roof` | bricks, terracotta, red\_terracotta, red\_concrete, granite | Warm-toned rooftops |

### Material-Focused

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `copper_patina` | oxidized\_copper, weathered\_copper, oxidized\_cut\_copper | Aged copper surfaces |
| `gilded_palace` | gold\_block, quartz\_block, yellow\_terracotta | Opulent / gilded interiors |
| `redstone_circuit` | redstone\_block, iron\_block, observer, stone\_bricks | Technical / redstone labs |
| `living_garden` | moss\_block, flowering\_azalea\_leaves, grass\_block, oak\_leaves | Overgrown organic forms |

### Age / Weathering

| Key | Primary blocks (descending weight) | Typical use |
|---|---|---|
| `ancient_ruins` | cracked\_stone\_bricks, mossy\_stone\_bricks, cobblestone, moss\_block | Heavily aged structures |
| `pristine_palace` | polished\_diorite, smooth\_quartz, polished\_granite, polished\_andesite | Pristine grand architecture |

---

## Using Presets in a Scene

```python
from litematica.materials import get_preset
from litematica.core.material import SingleBlockMaterial
from litematica.materials import LayeredMaterial

# Simple weighted preset
walls = get_preset("fortress_gray")

# Preset as layer in a LayeredMaterial
layered = LayeredMaterial(
    top=get_preset("natural_green"),    # mossy top
    side=get_preset("fortress_gray"),   # stone walls
    bottom=SingleBlockMaterial("minecraft:deepslate"),
)
```

---

## Backwards Compatibility

`TEXTURE_PRESETS` (a plain `dict` of the raw `_PRESET_DEFINITIONS`) is exported for code that previously imported from `textures.py`. Prefer `PRESETS` or `get_preset()` in new code.

Source: `litematica/materials/presets.py:485`

---

## Cross-references

- Material protocol — see [`index.md`](index.md)
- Using presets with smart materials — see [`smart.md`](smart.md)
- Scene assembly — see [`docs/api/scene/scene.md`](../scene/scene.md)
