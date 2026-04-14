# Legacy Code

This directory contains deprecated code preserved for reference.

## Archived Files

### `tauroid_litematic.py`
Early experimental torus-based structure generator. Superseded by the structured template system in `litematica/templates/`.

### `tools/`
Early command-line tools for generating basic shapes:
- `box_cli.py` - Box structure generator
- `cylinder_cli.py` - Cylinder structure generator
- `sphere_cli.py` - Sphere structure generator
- `torus_cli.py` - Torus structure generator
- `scene_cli.py` - Basic scene composition

**Deprecated:** These CLI tools have been superseded by:
1. The main CLI at `litematica/cli/` with comprehensive features
2. Template builders in `litematica/templates/` for parametric structures
3. The Scene API for programmatic composition

## Migration

If you were using code from this directory:

**Old CLI tools** → Use `python -m litematica` with the modern CLI
**tauroid_litematic.py** → Use template builders or the Shape API

See the main `MIGRATION.md` for detailed migration instructions.
