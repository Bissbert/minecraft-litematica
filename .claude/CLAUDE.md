# Litematica Framework - Project Context

This is a Python framework for generating complex Minecraft structures using Signed Distance Functions (SDFs) and exporting them to Litematica schematic files.

## Project Architecture

### Clean Separation of Concerns

```
litematica/
├── core/           # Core systems (materials, transforms, regions)
├── shapes/         # 13 geometric primitives (Box, Cylinder, Sphere, etc.)
├── operations/     # CSG operations (Union, Intersection, Difference)
├── materials/      # 39 material presets organized by theme
├── templates/      # Parametric structure builders
│   ├── base.py     # TemplateBuilder abstract class
│   ├── medieval/   # Medieval architecture (Fachwerk, Viking, Tower) ✓ Implemented
│   ├── fantasy/    # Fantasy structures (Arcane Tower, Crystal Sanctum) ✓ Implemented
│   ├── asian/      # Asian architecture (Pagoda, Pavilion) ✓ Implemented
│   ├── classical/  # Greek/Roman (temples, columns) - Agent ready
│   ├── modern/     # Contemporary (minimalist, brutalist, sci-fi) - Agent ready
│   ├── industrial/ # Factories, steampunk, mechanical - Agent ready
│   ├── underwater/ # Ocean monuments, submarines - Agent ready
│   ├── nether/     # Nether fortresses, bastions - Agent ready
│   ├── end/        # End cities, void structures - Agent ready
│   └── desert/     # Pyramids, sandstone temples - Agent ready
├── scene/          # Scene composition and element management
└── export/         # Litematica file export (.litematic format)

examples/
├── python/         # Python demonstration scripts
└── scenes/         # YAML scene definitions by theme
    ├── medieval/
    ├── fantasy/
    ├── underwater/
    ├── end/
    └── misc/

tests/
├── unit/           # Shape and material tests
└── integration/    # Template builder tests
```

## Key Concepts

### Signed Distance Functions (SDFs)
All shapes are defined mathematically using SDFs - functions that return the signed distance from any point in 3D space to the surface of the shape. Negative = inside, positive = outside, zero = on surface.

### Template Builders
Parametric structure generators that inherit from `TemplateBuilder` and implement a `build()` method returning a `Scene`. Located in category-specific directories (medieval/fantasy/asian).

### Material System
39 curated material presets organized by theme (basic, urban, wood, asian, fantasy, biomes, dimensions, roofing, classical, modern, industrial, ocean, special). Support for gradient materials for smooth transitions.

### Scene Composition
Scenes are built incrementally by adding elements (shape + material + transform + shell_thickness). Elements can use CSG operations for complex geometry.

### Export Pipeline
Scenes are voxelized (converted to Minecraft blocks) and exported to .litematic format for use with the Litematica mod.

## Common Workflows

### Using the Agent System

1. **General request**: Use `minecraft-orchestrator` - it will route to the appropriate specialist
2. **Specific style**: Can directly use specialized agent if you know which one
3. **Multi-style builds**: Orchestrator coordinates multiple specialists
4. **Hybrid designs**: Orchestrator helps blend different architectural styles

### Creating a New Template Builder

1. **Choose category**: Select from available categories:
   - **Implemented**: medieval, fantasy, asian
   - **Agent-ready**: classical, modern, industrial, underwater, nether, end, desert
   - **Or create new**: Add new category folder

2. **Use appropriate agent**: Use the matching architectural agent
   - @medieval-architect, @fantasy-architect, @asian-architect (for implemented)
   - @classical-architect, @modern-architect, etc. (for new categories)

3. **Create file**: `litematica/templates/{category}/your_builder.py`

4. **Inherit TemplateBuilder**: Implement `build()` method
   ```python
   from litematica.templates.base import TemplateBuilder
   from litematica.scene.scene import Scene

   class YourBuilder(TemplateBuilder):
       def build(self) -> Scene:
           scene = Scene(name="Your Structure", author="Builder")
           # Build implementation
           return scene
   ```

5. **Register**: Add to `{category}/__init__.py` and `templates/__init__.py`

6. **Test**: Create in `tests/integration/test_{category}.py`

7. **Example**: Add demo to `examples/python/` or `examples/scenes/{category}/`

### Building from Python

```python
from litematica.templates.medieval import GermanFachwerkBuilder

builder = GermanFachwerkBuilder(width=8.0, length=10.0, num_stories=2)
scene = builder.build()
scene.save_litematic("output/house.litematic")
```

### Building from YAML

```python
from litematica.scene.scene import Scene

scene = Scene.load_yaml("examples/scenes/medieval/tower.yaml")
scene.save_litematic("output/tower.litematic")
```

## Testing Philosophy

- **Unit tests**: Individual shapes, materials, operations (`tests/unit/`)
- **Integration tests**: Template builders end-to-end (`tests/integration/`)
- **Test all parameters**: Verify different configurations work correctly
- **Assert structure**: Check element counts, names, proper scene composition

## Design Principles

### Parametric Design
All template builders accept parameters for size, style, and detail level. Avoid hardcoded coordinates - use parameters and calculations.

### Material Hierarchy
Build structures with 4-8 materials:
- **Primary (2-3)**: Foundation, walls, roof
- **Accent (2-3)**: Trim, borders, details
- **Highlight (1-2)**: Decorative elements, lighting

### Modular Construction
Break builders into helper methods (`_add_foundation`, `_add_walls`, `_add_roof`) for clarity and reusability.

### Rich Detail
Create depth through layering, multiple shells, decorative elements, and architectural ornamentation.

## File Naming Conventions

- **Python files**: `snake_case.py` (e.g., `wizard_tower.py`)
- **Classes**: `PascalCase` + `Builder` (e.g., `WizardTowerBuilder`)
- **Output files**: `structure_name.litematic`
- **YAML scenes**: `examples/scenes/{theme}/name.yaml`
- **Tests**: `test_category.py` or `test_specific_builder.py`

## Development Tools

- **uv**: Python package manager (modern pip/poetry replacement)
- **pytest**: Testing framework
- **litemapy**: Library for Litematica file format
- **numpy**: Numerical operations for voxelization

## Current State (2025)

The framework has been reorganized with:
- Clean category-based template organization (medieval/fantasy/asian)
- 13 geometric shape primitives
- 39 curated material presets
- 7 parametric template builders
- Comprehensive test coverage
- Example scripts and YAML scenes

## Agent Specializations

### Orchestration
- **minecraft-orchestrator**: Main entry point for all structure creation, routes to specialized agents

### Architectural Styles
- **medieval-architect**: Castles, towers, timber frames, Viking halls
- **fantasy-architect**: Wizard towers, crystal sanctums, magical structures
- **asian-architect**: Pagodas, pavilions, temples, gardens
- **classical-architect**: Greek/Roman temples, columns, amphitheaters
- **modern-architect**: Contemporary, minimalist, sci-fi, brutalist
- **industrial-architect**: Factories, steampunk, mechanical structures
- **underwater-architect**: Ocean monuments, submarines, coral structures
- **nether-architect**: Nether fortresses, bastions, infernal structures
- **end-architect**: End cities, void structures, chorus gardens
- **desert-architect**: Pyramids, sandstone temples, mesa dwellings

### Technical Support
- **scene-composer**: Scene composition, CSG operations, spatial planning
- **geometry-math**: Pure SDF mathematics and geometric algorithms
- **shape-designer**: Shape implementation and voxelization
- **texture-preset-designer**: Material preset creation and palettes
- **litematica-expert**: Litematica file format and export details
