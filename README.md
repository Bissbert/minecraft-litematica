# Litematica Schematic Framework

A Python framework for generating Minecraft Litematica schematics using Signed Distance Functions (SDFs) and Constructive Solid Geometry (CSG).

## Features

- **13 Primitive Shapes**: Sphere, Box, Cylinder, Torus, Cone, Pyramid, Ellipsoid, Capsule, Plane, Helix, Dome, CurvedRoof, CrystalCluster
- **39 Texture Presets**: Comprehensive coverage of all Minecraft dimensions, biomes, and build styles
- **CSG Operations**: Union, Intersection, Difference with plane cutting support
- **Scene System**: YAML/JSON-based scene composition with transforms
- **CLI Tools**: Auto-generated command-line interface for all shapes

## Quick Start

### Generate All Templates

```bash
PYTHONPATH=. python scripts/generate_all_templates.py
```

### Generate a Scene from YAML

```bash
python -m litematica generate examples/scenes/medieval/medieval_tower.yaml -o output/tower.litematic
```

### Python API

```python
from litematica.shapes import Cone, Capsule, Dome
from litematica.operations.csg import Union
from litematica.materials.presets import get_preset

# Create shapes
roof = Cone(radius=10.0, height=15.0)
pillar = Capsule(radius=3.0, height=20.0)
dome = Dome.hemisphere(8.0)

# Apply textures
wood = get_preset("wood_medieval")
stone = get_preset("natural_stone")

# Combine with CSG
tower = Union(shapes=[pillar, roof])
blocks = tower.voxelize(shell_thickness=2.0)
```

## Available Shapes

| Shape | Parameters | Use Cases |
|-------|-----------|-----------|
| Sphere | radius | Balls, planets, rounded structures |
| Box | width, height, depth | Buildings, platforms, walls |
| Cylinder | radius, height | Towers, pillars, columns |
| Torus | major_radius, minor_radius | Rings, decorative elements |
| Cone | radius, height | Roofs, spires, pointed structures |
| Pyramid | base_width, base_depth, height | Temples, monuments |
| Ellipsoid | radius_x, radius_y, radius_z | Organic shapes, domes |
| Capsule | radius, height | Smooth pillars, rounded columns |
| Plane | normal, distance | CSG cutting, slicing |
| Helix | radius, height, turns, thickness | Spirals, DNA strands |
| Dome | radius, height | Dome roofs, igloos |
| CurvedRoof | base_width, base_depth, height, curvature, corner_upturn | East Asian roofs, pagodas |
| CrystalCluster | base_radius, cluster_height, num_crystals, crystal_variance, seed | Fantasy crystal formations |

## Available Textures (39 Total)

### Classic Overworld
- `plain`, `normal_city`, `eroded_city`, `ruins`, `natural_green`, `warm_roof`, `dark_castle`

### Wood & Natural
- `wood_medieval`, `natural_stone`, `living_garden`, `ancient_ruins`, `pristine_palace`

### Biome-Specific
- **Swamp**: `swamp_murk`, `mangrove_wetland`
- **Savanna**: `savanna_outpost`
- **Badlands**: `badlands_mesa`
- **Mushroom**: `mushroom_isle`
- **Cherry**: `cherry_grove`
- **Desert**: `desert_sandstone`
- **Frozen**: `frozen_spire`
- **Ocean**: `ocean_temple`, `coral_reef`
- **Jungle**: `jungle_temple`

### Dimensions
- **Nether**: `nether_ruins`, `volcanic_obsidian`
- **End**: `end_citadel`
- **Deep Dark**: `deep_dark_sculk`
- **Geodes**: `crystal_spire`
- **Caves**: `natural_stone`

### Architectural Styles
- **Medieval**: `fortress_gray`, `oriental_palace`
- **Classical**: `classical_marble`, `gilded_palace`
- **Modern**: `modern_minimalist`
- **Fantasy**: `enchanted_tower`
- **Industrial**: `industrial`, `steampunk_workshop`, `redstone_circuit`, `sci_fi_lab`

### Material-Focused
- **Copper**: `copper_patina`
- **Gold**: `gilded_palace`
- **Obsidian**: `volcanic_obsidian`

## Material Gradients

Gradients allow smooth transitions between two materials along an axis.

### YAML Syntax

```yaml
material:
  type: gradient
  axis: y                    # x, y, or z
  start: 0.0                 # Start position in world coordinates
  end: 20.0                  # End position in world coordinates
  material_a: natural_stone  # Material at start (preset name)
  material_b: plain          # Material at end (preset name or weighted)
```

### Python API

```python
from litematica.core.material import GradientMaterial
from litematica.materials.presets import get_preset

# Common patterns
gradient = GradientMaterial.vertical(
    material_a=get_preset("natural_stone"),
    material_b=get_preset("plain"),
    start=0.0,
    end=20.0
)

# Advanced: Custom weighted material as endpoint
from litematica.core.material import WeightedBlockMaterial

custom = WeightedBlockMaterial([
    ("diamond_block", 0.8),
    ("emerald_block", 0.2)
])

gradient = GradientMaterial.vertical(stone, custom, 0, 50)
```

### Common Use Cases

- **Vertical tower gradients**: Stone base transitioning to decorative top
- **Terrain blending**: Natural transitions between biome materials
- **Atmospheric effects**: Dark base to light top for depth perception
- **Material weathering**: Pristine to weathered along height

## Structure Templates

The framework includes parametric builders for common medieval structures:

### German Fachwerk Houses

Traditional half-timbered architecture with exposed wooden beams:

```python
from litematica.templates.medieval import GermanFachwerkBuilder

house = GermanFachwerkBuilder(
    width=8.0,           # Building width (6-12m typical)
    length=10.0,         # Building length (8-16m)
    num_stories=2,       # Number of floors (1-3)
    story_height=3.0,    # Height per floor (2.8-3.5m)
    roof_pitch=50,       # Roof angle (40-60 degrees)
    beam_pattern="x"     # "x", "k", or "vertical"
)

scene = house.build()
scene.save_litematic("my_fachwerk.litematic")
```

### Viking Longhouses

Norse great halls with steep thatched roofs:

```python
from litematica.templates.medieval import VikingLonghouseBuilder

longhouse = VikingLonghouseBuilder(
    length=25.0,             # Hall length (15-40m)
    width=6.0,               # Hall width (5-8m)
    wall_height=3.5,         # Wall height (3-4.5m)
    roof_pitch=55,           # Roof angle (50-65 degrees)
    roof_overhang=1.0,       # Overhang distance
    num_interior_posts=4     # Support posts (2-8)
)

scene = longhouse.build()
scene.save_litematic("viking_hall.litematic")
```

### Medieval Towers

Defensive watchtowers with crenellations or conical roofs:

```python
from litematica.templates.medieval import MedievalTowerBuilder

tower = MedievalTowerBuilder(
    radius=4.0,              # Tower radius (3-6m)
    height=20.0,             # Tower height (10-40m)
    num_floors=4,            # Interior floors (2-8)
    top_style="crenellated", # "crenellated" or "conical_roof"
    wall_thickness=2.0       # Wall thickness (1.5-3.0m)
)

scene = tower.build()
scene.save_litematic("watchtower.litematic")
```

### Fantasy & Asian Structures

The framework includes parametric builders for fantasy and Asian architecture:

#### Arcane Spiral Towers

Fantasy wizard towers with visible spiral staircases and floating crystal rings:

```python
from litematica.templates.fantasy import ArcaneSpiralTowerBuilder

tower = ArcaneSpiralTowerBuilder(
    radius=5.0,              # Tower radius (4-8m)
    height=35.0,             # Tower height (20-50m)
    num_floors=6,            # Interior floors (3-10)
    spiral_turns=4.0,        # Helix staircase rotations (2-6)
    num_crystal_rings=3,     # Floating Torus rings (2-5)
    include_balcony=True,    # Top observation balcony
    dome_height_ratio=0.3    # Observatory dome height ratio (0.2-0.4)
)

scene = tower.build()
scene.save_litematic("wizard_tower.litematic")
```

**Features**: Foundation, gradient tower body (enchanted_tower → crystal_spire), Helix staircase, floating Torus rings with accent Spheres, Dome observatory, optional balcony with pillars.

#### Enchanted Crystal Sanctums

Ground-level meditation chambers with suspended crystals in 3D energy cages:

```python
from litematica.templates.fantasy import EnchantedCrystalSanctumBuilder

sanctum = EnchantedCrystalSanctumBuilder(
    outer_radius=12.0,       # Chamber radius (8-20m)
    height=18.0,             # Chamber height (14-25m)
    pillar_height=12.0,      # Corner pillar height (10-20m)
    num_star_points=5,       # Star foundation points (4-8)
    crystal_height=3.5,      # Central crystal size (2-5m)
    num_horizontal_rings=3,  # Horizontal energy rings (2-5)
    num_vertical_rings=2,    # Vertical energy rings (2-3)
    include_alcoves=True     # Corner enchanting alcoves
)

scene = sanctum.build()
scene.save_litematic("crystal_sanctum.litematic")
```

**Features**: Star-shaped foundation (CSG Union of rotated Pyramids), central pit, corner pillars with gradients and Cone capitals, floating Ellipsoid crystal, 3D Torus energy cage, ceiling Dome, CrystalCluster decorations, optional alcoves.

#### Japanese Pagodas

Buddhist multi-tiered temple towers with ornamental spires:

```python
from litematica.templates.asian import JapanesePagodaBuilder

pagoda = JapanesePagodaBuilder(
    num_tiers=5,             # Number of tiers (3-7)
    base_width=10.0,         # First tier width (8-15m)
    tier_height=4.0,         # Height per tier (3-5m)
    tier_reduction=0.75,     # Scale reduction per tier (0.7-0.8)
    roof_overhang=1.5,       # Roof overhang distance (1-2.5m)
    roof_pitch=30.0,         # Roof pitch angle (25-40 degrees)
    spire_height=4.0         # Top spire height (3-6m)
)

scene = pagoda.build()
scene.save_litematic("pagoda.litematic")
```

**Features**: Foundation platform, central pillar (shinbashira), tiered Box bodies with corner Cylinder posts, CurvedRoof shapes (with Pyramid fallback), dougong-style brackets, 9-ring spire (kurin) with Sphere jewel (hōju). Geometric reduction maintains historical proportions (0.7-0.8 ratio).

#### Chinese Pavilions

Imperial ceremonial architecture with double-eaved roofs and dougong brackets:

```python
from litematica.templates.asian import ChinesePavilionBuilder

pavilion = ChinesePavilionBuilder(
    hall_width=16.0,         # Hall width (12-24m)
    hall_depth=12.0,         # Hall depth (10-20m)
    hall_height=8.0,         # Hall interior height (6-12m)
    num_columns_width=5,     # Columns along width (3, 5, 7 - odd numbers)
    num_columns_depth=3,     # Columns along depth (3, 5 - odd numbers)
    roof_tiers=2,            # Roof tiers (1 or 2)
    roof_overhang=2.5,       # Roof overhang (1.5-3.5m)
    platform_tiers=3         # Platform tiers (1-3)
)

scene = pavilion.build()
scene.save_litematic("chinese_pavilion.litematic")
```

**Features**: Triple-tiered platform, hall body, 5×3 Cylinder column grid, dougong brackets (3-box simplified system per column), double-eaved CurvedRoof system (with Pyramid fallback), ridge beam with Cone ornaments, front stairs, comprehensive balustrade system. Respects Chinese numerology (odd column counts).

### Customization

All templates support:
- Parametric sizing and proportions
- Material substitution via scene editing
- YAML export for manual tweaking
- Gradient materials for weathering effects

## Example Scenes

The `examples/` directory contains demonstration Python scripts and YAML scenes:

### Python Examples (`examples/python/`)
- **template_demo.py** - Medieval structures (Fachwerk, Viking, Tower)
- **fantasy_asian_demo.py** - Fantasy and Asian architecture demos
- **gradient_api_demo.py** - Material gradient demonstrations

### YAML Scenes (`examples/scenes/`)
Organized by theme: medieval, fantasy, underwater, end, misc

1. **medieval/medieval_tower.yaml** - Wooden tower with conical roof
2. **underwater/ocean_monument.yaml** - Underwater temple with pyramids
3. **misc/jungle_temple.yaml** - Overgrown ruins with domes
4. **end/end_city.yaml** - Purple End citadel with capsule pillars
5. **misc/crystal_cavern.yaml** - Magical cave with helix columns
6. **end/ancient_city.yaml** - Deep Dark city with sculk
7. **fantasy/gradient_tower.yaml** - Tower demonstrating vertical material gradients

## Architecture

### SDF-Based Geometry
All shapes are defined using Signed Distance Functions:
- `f(x,y,z) < 0` → inside the shape
- `f(x,y,z) = 0` → on the surface
- `f(x,y,z) > 0` → outside the shape

### CSG Operations
Boolean operations combine shapes:
- **Union**: `min(sdf_a, sdf_b)` - combine shapes
- **Intersection**: `max(sdf_a, sdf_b)` - keep overlap only
- **Difference**: `max(sdf_a, -sdf_b)` - subtract shapes

### Voxelization
SDF shapes are converted to Minecraft blocks:
- Shell mode: Generate hollow structures with thickness
- Solid mode: Fill entire interior
- Automatic bounding box optimization

## Project Structure

```
litematica/
├── core/                 # Core framework components
│   ├── shape.py          # BaseShape abstraction
│   ├── material.py       # Material system (weighted, gradient)
│   ├── transform.py      # 4x4 transformation matrices
│   └── types.py          # Type definitions
├── shapes/               # 13 shape primitives
│   ├── sphere.py         # Sphere, Box, Cylinder
│   ├── cone.py           # Cone, Pyramid
│   ├── capsule.py        # Capsule, Ellipsoid
│   ├── helix.py          # Helix, Torus
│   ├── dome.py           # Dome
│   ├── plane.py          # Plane (for CSG cutting)
│   └── ...               # Advanced shapes (CurvedRoof, CrystalCluster, etc.)
├── materials/
│   └── presets.py        # 39 texture presets
├── operations/
│   ├── csg.py            # CSG operations (Union, Intersection, Difference)
│   └── transforms.py     # Transform operations
├── templates/            # Parametric structure builders
│   ├── base.py           # TemplateBuilder abstract class
│   ├── medieval/         # Medieval architecture (Fachwerk, Viking, Tower)
│   ├── fantasy/          # Fantasy structures (Arcane Tower, Crystal Sanctum)
│   └── asian/            # Asian architecture (Pagoda, Pavilion)
├── scene/
│   ├── scene.py          # Scene composition and YAML loading
│   └── serialization.py  # Scene serialization
├── export/
│   └── litematic.py      # Litematica file export
└── cli/                  # Command-line interface
    ├── main.py
    └── base.py

examples/
├── python/               # Python demonstration scripts
└── scenes/               # YAML scenes by theme (medieval, fantasy, etc.)

tests/
├── unit/                 # Unit tests (shapes, materials)
└── integration/          # Integration tests (templates)

scripts/
├── generate_all_templates.py  # Generate all template examples
└── legacy/               # Archived legacy code

output/                   # Generated .litematic files (gitignored)
```

## Testing

Run the test suites:

```bash
# Run all tests
pytest tests/ -v

# Run unit tests only (shapes, materials, gradients)
pytest tests/unit/ -v

# Run integration tests only (template builders)
pytest tests/integration/ -v

# Run with coverage report
pytest tests/ --cov=litematica --cov-report=term
```

All tests validate:
- Shape instantiation and parameters (33 tests total)
- SDF computation accuracy
- Bounding box calculation
- CSG operation correctness
- Voxelization output
- Texture preset loading (39 presets)
- Template builders (7 builders)
- Gradient material system
- Current coverage: 72%

## Advanced Usage

### Custom Shapes via CSG

```python
from litematica.shapes import Sphere, Cone, Plane
from litematica.operations.csg import Union, Intersection, Difference

# Ice cream cone
sphere_scoop = Sphere(radius=5.0)
cone = Cone(radius=4.0, height=10.0)
ice_cream = Union(shapes=[sphere_scoop, cone])

# Cut a sphere in half
sphere = Sphere(radius=10.0)
cutting_plane = Plane(normal_x=0.0, normal_y=-1.0, normal_z=0.0, distance=0.0)
hemisphere = Intersection(shapes=[sphere, cutting_plane])

# Hollow sphere
outer = Sphere(radius=10.0)
inner = Sphere(radius=8.0)
shell = Difference(base=outer, subtract=[inner])
```

### YAML Scene Format

```yaml
name: "My Structure"
author: "Builder"
description: "A custom build"
seed: 12345

elements:
  - name: tower
    shape:
      type: capsule
      radius: 5.0
      height: 20.0
    material: wood_medieval
    shell_thickness: 2.0
    transform:
      translate: [0, 10, 0]

  - name: roof
    shape:
      type: cone
      radius: 7.0
      height: 12.0
    material: warm_roof
    shell_thickness: 2.0
    transform:
      translate: [0, 26, 0]
```

## Requirements

- Python 3.8+
- NumPy
- litemapy (for .litematic file export)

## License

[Add your license here]

## Credits

Built using Signed Distance Functions and Constructive Solid Geometry principles. Implements the Litematica schematic format for Minecraft.
