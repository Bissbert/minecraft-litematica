# Examples

This directory contains example Python scripts and YAML scene definitions demonstrating the Litematica framework.

## Directory Structure

```
examples/
├── python/          # Python example scripts
│   ├── template_demo.py
│   ├── fantasy_asian_demo.py
│   └── gradient_api_demo.py
└── scenes/          # YAML scene definitions
    ├── medieval/    # Medieval structures
    ├── fantasy/     # Fantasy and magical structures
    ├── underwater/  # Ocean monuments and underwater builds
    ├── end/         # End dimension structures
    └── misc/        # Miscellaneous structures
```

## Python Examples

### `python/template_demo.py`
Demonstrates parametric template builders for medieval structures:
- German Fachwerk houses
- Viking longhouses
- Medieval towers

### `python/fantasy_asian_demo.py`
Demonstrates fantasy and Asian architecture templates:
- Arcane spiral towers
- Enchanted crystal sanctums
- Japanese pagodas
- Chinese pavilions

### `python/gradient_api_demo.py`
Demonstrates gradient material system for weathering and color transitions.

## YAML Scenes

YAML files provide declarative structure definitions that can be loaded and generated without writing Python code. Use the CLI:

```bash
# Generate a structure from YAML
python -m litematica generate scenes/medieval/fachwerk_cottage.yaml -o output/cottage.litematic

# List all available YAML scenes
find examples/scenes -name "*.yaml"
```

### Medieval Theme
- `medieval/fachwerk_cottage.yaml` - Traditional German timber-frame house
- `medieval/medieval_tower.yaml` - Stone defensive tower
- `medieval/castle_ruins.yaml` - Weathered castle remains
- `medieval/tower_stack.yaml` - Multi-tower keep

### Fantasy Theme
- `fantasy/gradient_tower.yaml` - Wizard tower with material gradients
- `fantasy/ring_planet.yaml` - Floating planetary ring structure

### Underwater Theme
- `underwater/ocean_monument.yaml` - Prismarine temple

### End Dimension
- `end/end_city.yaml` - End city structures
- `end/ancient_city.yaml` - Deep dark ancient city

### Miscellaneous
- `misc/crystal_cavern.yaml` - Amethyst geode cavern
- `misc/jungle_temple.yaml` - Mossy temple ruins
