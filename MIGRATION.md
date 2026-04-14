# Migration Guide

This guide helps you migrate from the old project structure to the new clean architecture.

## Breaking Changes Summary

### 1. Template Builder Imports

**Before:**
```python
from litematica.templates.builders import (
    GermanFachwerkBuilder,
    VikingLonghouseBuilder,
    MedievalTowerBuilder,
    ArcaneSpiralTowerBuilder,
    EnchantedCrystalSanctumBuilder,
    JapanesePagodaBuilder,
    ChinesePavilionBuilder
)
```

**After:**
```python
# Option 1: Import from category modules
from litematica.templates.medieval import (
    GermanFachwerkBuilder,
    VikingLonghouseBuilder,
    MedievalTowerBuilder,
)
from litematica.templates.fantasy import (
    ArcaneSpiralTowerBuilder,
    EnchantedCrystalSanctumBuilder,
)
from litematica.templates.asian import (
    JapanesePagodaBuilder,
    ChinesePavilionBuilder,
)

# Option 2: Import from main templates module (backwards compatible)
from litematica.templates import (
    GermanFachwerkBuilder,
    VikingLonghouseBuilder,
    MedievalTowerBuilder,
    ArcaneSpiralTowerBuilder,
    EnchantedCrystalSanctumBuilder,
    JapanesePagodaBuilder,
    ChinesePavilionBuilder,
)
```

### 2. Output Directory

Generated `.litematic` files are now saved to `output/` instead of `structs/`.

**Before:**
```python
scene.save_litematic("structs/my_structure.litematic")
```

**After:**
```python
scene.save_litematic("output/my_structure.litematic")
```

### 3. Build Script

**Before:**
```bash
python generate_structs.py
```

**After:**
```bash
PYTHONPATH=. python scripts/generate_all_templates.py
# or
python -m scripts.generate_all_templates
```

### 4. Legacy Code

The following files have been moved to `scripts/legacy/`:

- `tauroid_litematic.py` → `scripts/legacy/tauroid_litematic.py`
- `tools/*.py` → `scripts/legacy/tools/*.py`
- `textures.py` → **Deleted** (use `litematica.materials.presets` instead)

**Before:**
```python
from textures import TEXTURE_PRESETS
```

**After:**
```python
from litematica.materials.presets import PRESETS, get_preset

# Get a preset
stone = get_preset("natural_stone")
```

### 5. Example Files

Examples have been reorganized:

**Before:**
```
examples/
├── template_demo.py
├── fantasy_asian_demo.py
├── gradient_api_demo.py
├── fachwerk_cottage.yaml
├── medieval_tower.yaml
└── ...
```

**After:**
```
examples/
├── README.md
├── python/
│   ├── template_demo.py
│   ├── fantasy_asian_demo.py
│   └── gradient_api_demo.py
└── scenes/
    ├── medieval/
    ├── fantasy/
    ├── underwater/
    ├── end/
    └── misc/
```

### 6. Test Files

Tests have been organized by type:

**Before:**
```
test_templates.py
test_fantasy_asian.py
test_gradients.py
test_new_shapes.py
test_phase2_phase3.py
```

**After:**
```
tests/
├── unit/
│   ├── test_gradients.py
│   ├── test_new_shapes.py
│   └── test_phase2_phase3.py
└── integration/
    ├── test_templates.py
    └── test_fantasy_asian.py
```

## Step-by-Step Migration

### For Python Scripts Using Templates

1. **Update your imports:**
   ```python
   # Old
   from litematica.templates.builders import GermanFachwerkBuilder

   # New (option 1 - recommended)
   from litematica.templates.medieval import GermanFachwerkBuilder

   # New (option 2 - backwards compatible)
   from litematica.templates import GermanFachwerkBuilder
   ```

2. **Update output paths:**
   ```python
   # Old
   scene.save_litematic("structs/house.litematic")

   # New
   scene.save_litematic("output/house.litematic")
   ```

3. **Test your code:**
   ```bash
   python your_script.py
   ```

### For YAML Scene Definitions

No changes needed! YAML scenes work the same way.

### For Custom Templates

If you created custom template builders:

1. **Inherit from TemplateBuilder:**
   ```python
   from litematica.templates.base import TemplateBuilder

   class MyCustomBuilder(TemplateBuilder):
       def build(self) -> Scene:
           # Your implementation
           pass
   ```

2. **Follow the new directory structure** if adding to the main codebase:
   - Medieval structures → `litematica/templates/medieval/`
   - Fantasy structures → `litematica/templates/fantasy/`
   - Asian structures → `litematica/templates/asian/`

## Compatibility Notes

### Backwards Compatible

The main `litematica.templates` module still exports all builders, so this import pattern still works:

```python
from litematica.templates import GermanFachwerkBuilder
```

This provides a smooth migration path.

### Not Backwards Compatible

- Import path `litematica.templates.builders` no longer exists
- `textures.py` module removed (use `litematica.materials.presets`)
- Output directory changed from `structs/` to `output/`
- Build script renamed and moved

## Need Help?

If you encounter issues during migration:

1. Check this migration guide
2. Review the examples in `examples/python/`
3. Look at the test files in `tests/`
4. Check the CHANGELOG.md for detailed changes

## Validation

After migrating, validate your setup:

```bash
# Run all tests
pytest tests/ -v

# Generate all templates
PYTHONPATH=. python scripts/generate_all_templates.py

# Check imports work
python -c "from litematica.templates import GermanFachwerkBuilder; print('✓ Imports work')"
```
