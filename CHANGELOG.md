# Changelog

All notable changes to the Litematica framework project.

## [Unreleased] - 2025-01-XX

### 🏗️ Major Refactoring - Clean Architecture

This release represents a complete reorganization of the project structure for better maintainability, scalability, and developer experience.

### Added

#### New Structure
- ✅ **Category-based template organization**: Templates now organized by architectural style
  - `litematica/templates/medieval/` - German Fachwerk, Viking, Medieval Tower
  - `litematica/templates/fantasy/` - Arcane Tower, Crystal Sanctum
  - `litematica/templates/asian/` - Japanese Pagoda, Chinese Pavilion
- ✅ **Base class for templates**: `litematica/templates/base.py` with `TemplateBuilder` abstract class
- ✅ **Organized test structure**:
  - `tests/unit/` - Unit tests for shapes, materials, gradients
  - `tests/integration/` - Integration tests for template builders
  - `tests/conftest.py` - Pytest configuration and fixtures
- ✅ **Examples organization**:
  - `examples/python/` - Python demonstration scripts
  - `examples/scenes/` - YAML scene definitions by theme
  - `examples/README.md` - Comprehensive examples documentation
- ✅ **Scripts directory**:
  - `scripts/generate_all_templates.py` - Generate all template examples
  - `scripts/legacy/` - Archived legacy code with documentation
- ✅ **Output directory**: `output/` for generated .litematic files (gitignored)

#### Documentation
- ✅ **MIGRATION.md** - Complete migration guide with before/after examples
- ✅ **CHANGELOG.md** - This file
- ✅ **Enhanced README files** across the project structure

### Changed

#### Breaking Changes

⚠️ **Import paths changed** - see MIGRATION.md for details

**Before:**
```python
from litematica.templates.builders import GermanFachwerkBuilder
```

**After (recommended):**
```python
from litematica.templates.medieval import GermanFachwerkBuilder
```

**After (backwards compatible):**
```python
from litematica.templates import GermanFachwerkBuilder
```

⚠️ **Output directory changed** from `structs/` to `output/`

**Before:**
```python
scene.save_litematic("structs/my_structure.litematic")
```

**After:**
```python
scene.save_litematic("output/my_structure.litematic")
```

⚠️ **Build script renamed and moved**

**Before:** `python generate_structs.py`

**After:** `PYTHONPATH=. python scripts/generate_all_templates.py`

#### File Moves

- `litematica/templates/builders.py` → Split into category modules:
  - `litematica/templates/medieval/fachwerk.py` (GermanFachwerkBuilder)
  - `litematica/templates/medieval/viking.py` (VikingLonghouseBuilder)
  - `litematica/templates/medieval/tower.py` (MedievalTowerBuilder)
  - `litematica/templates/fantasy/arcane_tower.py` (ArcaneSpiralTowerBuilder)
  - `litematica/templates/fantasy/sanctum.py` (EnchantedCrystalSanctumBuilder)
  - `litematica/templates/asian/pagoda.py` (JapanesePagodaBuilder)
  - `litematica/templates/asian/pavilion.py` (ChinesePavilionBuilder)

- Test files moved from root to `tests/`:
  - `test_templates.py` → `tests/integration/test_templates.py`
  - `test_fantasy_asian.py` → `tests/integration/test_fantasy_asian.py`
  - `test_gradients.py` → `tests/unit/test_gradients.py`
  - `test_new_shapes.py` → `tests/unit/test_new_shapes.py`
  - `test_phase2_phase3.py` → `tests/unit/test_phase2_phase3.py`

- Example files reorganized:
  - Python examples → `examples/python/`
  - YAML scenes → `examples/scenes/{theme}/`

- Legacy code archived:
  - `tauroid_litematic.py` → `scripts/legacy/tauroid_litematic.py`
  - `tools/` → `scripts/legacy/tools/`
  - Added `scripts/legacy/README.md` with migration guidance

- Build script updated:
  - `generate_structs.py` → `scripts/generate_all_templates.py`
  - Updated imports to use new module structure
  - Updated output path to `output/`

### Removed

- ❌ `litematica/templates/builders.py` - Monolithic builder file (split into categories)
- ❌ `textures.py` - Backwards-compatibility shim (use `litematica.materials.presets`)
- ❌ Generated `.litematic` files from root directory
- ❌ `structs/` directory (replaced by `output/`)

### Fixed

- ✅ All tests updated with correct import paths
- ✅ All 33 tests passing with new structure
- ✅ Template generation verified working
- ✅ Import statements consistently using new module structure

### Project Statistics

**Before Refactoring:**
- 1 monolithic builders.py file (1,434 lines)
- 5 test files in root directory
- 14 example files mixed in one directory
- Legacy code scattered in root
- No clear architecture separation

**After Refactoring:**
- 7 focused builder files (165-308 lines each)
- Organized test structure (unit vs integration)
- Categorized examples (python vs scenes, by theme)
- Clear separation of concerns
- 72% code coverage maintained
- All 33 tests passing

### Migration Path

**Immediate (Recommended):**
```bash
# Update imports in your code (see MIGRATION.md)
# Update output paths from "structs/" to "output/"
# Test your changes
pytest tests/ -v
```

**Gradual (Backwards Compatible):**
```python
# This still works (backwards compatibility maintained):
from litematica.templates import GermanFachwerkBuilder
```

**Validation:**
```bash
# Verify everything works
PYTHONPATH=. python scripts/generate_all_templates.py
pytest tests/ -v
```

### Development

**To generate all templates:**
```bash
PYTHONPATH=. python scripts/generate_all_templates.py
```

**To run tests:**
```bash
pytest tests/ -v           # All tests
pytest tests/unit/ -v      # Unit tests only
pytest tests/integration/  # Integration tests only
```

**To check test coverage:**
```bash
pytest tests/ --cov=litematica --cov-report=term
```

## Previous Versions

### [0.1.0] - Prior to refactoring

Initial implementation with:
- 7 template builders in monolithic file
- Basic shape primitives (Box, Cylinder, Sphere, Cone, Pyramid, Ellipsoid)
- Advanced shapes (Capsule, Plane, Helix, Dome, Torus, CrenellatedCylinder, CurvedRoof, CrystalCluster)
- 39 material presets
- Gradient material system
- CSG operations (Union, Intersection, Difference)
- Scene composition API
- Litematic export functionality

---

## Legend

- ✅ Added
- 🔄 Changed
- ⚠️ Breaking change
- ❌ Removed
- 🐛 Fixed
- 🏗️ Refactoring

---

For migration help, see [MIGRATION.md](MIGRATION.md).
