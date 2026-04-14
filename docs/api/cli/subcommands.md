# CLI Subcommands — Detailed Reference

> **Diataxis type:** Reference

**Source:** `litematica/cli/main.py`, `litematica/cli/base.py`

This page documents every subcommand of the `litematica` CLI. Each section covers
arguments, behaviour, exit codes, and runnable examples.

For the overall parser architecture and entry-point documentation, see
[index.md](./index.md).

---

## `<shape>` — Auto-Generated Shape Commands

**Handler:** `run_shape_cli()` in `litematica/cli/base.py:135-199`

One subcommand is registered for every key in `SHAPE_REGISTRY`. The 17 shapes
available at the time of writing are:

`torus`, `sphere`, `cylinder`, `box`, `cone`, `pyramid`, `ellipsoid`, `capsule`,
`plane`, `helix`, `dome`, `crenellated_cylinder`, `curved_roof`, `crystal_cluster`,
`sweep`, `loft`, `heightmap`

**Source:** `litematica/shapes/__init__.py:26-45`

### Shape-Specific Arguments

Each shape declares a `parameters: ClassVar[List[ShapeParameter]]` list. The CLI
converts each `ShapeParameter` to an argparse argument:

| `ShapeParameter` field | argparse mapping |
|---|---|
| `name` | `--{name.replace('_', '-')}` |
| `param_type` | `type=` |
| `description` | `help=` |
| `default=None` | `required=True` |
| `default=<value>` | `default=<value>` |

**Source:** `litematica/cli/base.py:26-38`

### Common Arguments (all shape subcommands)

**Source:** `litematica/cli/base.py:41-133`

#### transform group

| Argument | Type | Default | Description |
|---|---|---|---|
| `--translate X Y Z` | `float float float` | `0 0 0` | Translation offset applied after rotation |
| `--rotate-x` | `float` | `0.0` | Rotation around X axis, degrees |
| `--rotate-y` | `float` | `0.0` | Rotation around Y axis, degrees |
| `--rotate-z` | `float` | `0.0` | Rotation around Z axis, degrees |

#### material group

| Argument | Type | Default | Description |
|---|---|---|---|
| `--preset` | `str` | `"plain"` | Named material preset. Use `litematica presets` for the full list. |
| `--list-presets` | flag | — | Print all preset names and exit immediately (no `.litematic` file is written). |

#### shell group

| Argument | Type | Default | Description |
|---|---|---|---|
| `--shell-thickness` | `float` | `2.0` | Shell depth in blocks. `0.0` = solid fill. |

#### output group

| Argument | Type | Default | Description |
|---|---|---|---|
| `-o / --output` | `str` | `<shape_name>.litematic` | Output file path. |
| `--name` | `str` | `<ShapeName>` (title-cased) | Schematic name shown in Litematica's UI. |
| `--author` | `str` | `""` | Author string embedded in the schematic. |
| `--description` | `str` | `""` | Free-text description embedded in the schematic. |
| `--seed` | `int` | `None` | Random seed for reproducible material selection. |

#### `--seed` collision guard

Some shapes declare their own `--seed` parameter in `ShapeParameter`. If a shape
already registered `--seed` via `add_shape_arguments`, the common argument block
skips adding a second one to avoid an argparse `argparse.ArgumentError`.

**Source:** `litematica/cli/base.py:125-132`

```python
if "--seed" not in parser._option_string_actions:
    output_group.add_argument("--seed", type=int, default=None, ...)
```

This is the only shape-specific edge case in the argument generation pipeline.

### Behaviour

1. If `--list-presets` is set: print preset names and return immediately. No export.
2. Extract shape parameters from `args` by matching `param.name` to `args.<name>`.
3. Construct the shape instance.
4. Build a `Transform` by chaining `rotation_x → rotation_y → rotation_z → translation`.
5. Look up the material preset; print an error and return if not found.
6. Construct a `Scene` and call `scene.add(shape, material, transform, shell_thickness)`.
7. Call `export_scene(scene, output_path)` (single-region).

**Source:** `litematica/cli/base.py:135-199`

### Exit Codes

| Code | Condition |
|---|---|
| `0` | Export succeeded |
| `1` | Unknown preset name, export error, or any unhandled exception |

### Examples

```bash
# Solid sphere, stone preset, output to sphere.litematic
python -m litematica sphere --radius 15 --preset stone --shell-thickness 0

# Torus with custom translation and output path
python -m litematica torus \
    --major-radius 10 \
    --minor-radius 3 \
    --preset ruins \
    --translate 5 0 5 \
    -o ring.litematic

# List all available presets and exit
python -m litematica sphere --radius 1 --list-presets

# Hollow cylinder with author metadata and reproducible seed
python -m litematica cylinder \
    --radius 8 \
    --height 12 \
    --preset oak_planks \
    --shell-thickness 1.0 \
    --seed 12345 \
    --name "Wooden Tower" \
    --author "Dev" \
    -o tower.litematic
```

---

## `scene` — Build from Scene File

**Handler:** `run_scene_command()` — `litematica/cli/main.py:115-144`

Loads a YAML or JSON scene definition and exports it to `.litematic`.

### Arguments

| Argument | Required | Description |
|---|---|---|
| `file` | yes (positional) | Path to the scene definition file (`.yaml`, `.yml`, or `.json`). |
| `-o / --output` | no | Output `.litematic` path. If omitted, derived from input: `path/to/scene.yaml` → `path/to/scene.litematic`. |

**Source:** `litematica/cli/main.py:47-61`

### File Format Detection

| File extension | Loader called |
|---|---|
| `.yaml` or `.yml` | `load_scene_yaml` |
| `.json` | `load_scene_json` |
| anything else | Try `load_scene_yaml`; on failure, try `load_scene_json` |

**Source:** `litematica/cli/main.py:122-132`

### Output Path Derivation

When `-o` is not specified:

```python
if "." in path:
    output = path.rsplit(".", 1)[0] + ".litematic"
else:
    output = path + ".litematic"
```

`examples/scenes/medieval/tower.yaml` → `examples/scenes/medieval/tower.litematic`

**Source:** `litematica/cli/main.py:133-140`

### Exit Codes

| Code | Condition |
|---|---|
| `0` | File loaded and exported successfully |
| `1` | File not found, parse error, scene produces no blocks, or `litemapy` missing |

### Examples

```bash
# YAML scene with auto-derived output path
python -m litematica scene examples/scenes/medieval/tower.yaml

# JSON scene with explicit output path
python -m litematica scene my_scene.json -o output/my_build.litematic
```

**Python equivalent:**

```python
from litematica.scene.scene import Scene

scene = Scene.load_yaml("examples/scenes/medieval/tower.yaml")
scene.save_litematic("output/tower.litematic")
```

---

## `presets` — List Material Presets

**Handler:** `run_presets_command()` — `litematica/cli/main.py:147-150`

Prints all available material preset names to stdout.

### Arguments

None.

**Source:** `litematica/cli/main.py:63-65`

### Behaviour

Calls `litematica.materials.list_presets()`, which prints preset names grouped by
theme (basic, urban, wood, asian, fantasy, biomes, dimensions, roofing, classical,
modern, industrial, ocean, special).

### Exit Codes

| Code | Condition |
|---|---|
| `0` | Always (unless an unhandled exception occurs) |

### Example

```bash
python -m litematica presets
```

---

## `info` — Inspect a `.litematic` File

**Handler:** `run_info_command()` — `litematica/cli/main.py:153-175`

Prints region dimensions, block counts, and palette statistics for an existing
`.litematic` file without loading the full framework Scene.

### Arguments

| Argument | Required | Description |
|---|---|---|
| `file` | yes (positional) | Path to the `.litematic` file to inspect. |

**Source:** `litematica/cli/main.py:70-74`

### Output Format

```
File: my_build.litematic
Author: Alice    Name: My Build
Regions: 2
  - Main: 32x24x32 (24576 cells, 8100 non-air, 12 palette entries)
  - Roof: 34x8x34 (9248 cells, 2210 non-air, 6 palette entries)
Total non-air blocks: 10310
```

**Source:** `litematica/cli/main.py:158-175`

For each region the output includes:
- Region name
- Width × Height × Length (absolute values — negative region dimensions in litemapy
  are normalised with `abs()`)
- Cell volume (`W * H * L`)
- Non-air block count (iterates `region.allblockpos()`)
- Palette entry count

### Exit Codes

| Code | Condition |
|---|---|
| `0` | File read and statistics printed |
| `1` | File not found, corrupt NBT, or `litemapy` missing |

### Example

```bash
python -m litematica info output/my_build.litematic
```

**Python equivalent (partial):**

```python
from litemapy import Schematic

schem = Schematic.load("output/my_build.litematic")
for name, region in schem.regions.items():
    print(name, region.width, region.height, region.length)
```

---

## `list` — List Registry Contents

**Handler:** `run_list_command()` — `litematica/cli/main.py:178-211`

Prints the contents of the shape, material, and/or component registries.

### Arguments

| Argument | Required | Default | Choices | Description |
|---|---|---|---|---|
| `kind` | no | `"all"` | `shapes`, `materials`, `components`, `all` | Which registry to print. |

**Source:** `litematica/cli/main.py:77-87`

### Output Format

```
Shapes:
  box                      Axis-aligned rectangular box
  capsule                  Capsule (cylinder with hemispherical caps)
  ...

Materials:
  acacia_planks
  andesite
  ...

Components:
  imported_region
  stamp
```

For shapes: the first line of `shape_description` is shown alongside the name
(padded to 24 characters).

For materials: falls back to `list_presets()` if `PRESETS` dict is unavailable.

For components: imports `COMPONENT_REGISTRY` and lists registered names sorted
alphabetically. Prints a fallback message if the registry import fails.

**Source:** `litematica/cli/main.py:182-211`

### Exit Codes

| Code | Condition |
|---|---|
| `0` | Always |

### Examples

```bash
# List everything
python -m litematica list

# List only shapes
python -m litematica list shapes

# List only components
python -m litematica list components
```

---

## `new` — Scaffold a Shape or Component

**Handler:** `run_new_command()` — `litematica/cli/main.py:265-287`

Writes a stub Python file for a new shape or component class. Refuses to overwrite
an existing file.

### Arguments

| Argument | Required | Description |
|---|---|---|
| `kind` | yes (positional) | `shape` or `component` |
| `name` | yes (positional) | Class name in PascalCase (e.g. `SpiralRamp`) |
| `-o / --output` | no | Output file path. Default: `litematica/shapes/<snake>.py` for shapes, `litematica/components/<snake>.py` for components. |

**Source:** `litematica/cli/main.py:89-100`

### Name Validation

```python
if not name or not name[0].isupper():
    raise SystemExit(f"Name must be PascalCase (got {name!r})")
```

**Source:** `litematica/cli/main.py:270-271`

The name is converted to `snake_case` using `_to_snake_case()` to derive the default
file name. The conversion inserts an underscore before each uppercase letter that is
preceded by a lowercase letter (e.g. `SpiralRamp` → `spiral_ramp`).

**Source:** `litematica/cli/main.py:256-262`

### Generated Stubs

**Shape stub** (`litematica/cli/main.py:214-237`):

```python
"""Stub shape: {name}."""

from dataclasses import dataclass
from ..core.shape import BaseShape
from ..core.types import Vec3

@dataclass
class {name}(BaseShape):
    """TODO: describe the shape and its parameters."""
    radius: float = 1.0
    shape_description = "TODO: short description for CLI help"

    def signed_distance(self, point: Vec3) -> float:
        x, y, z = point
        return (x * x + y * y + z * z) ** 0.5 - self.radius

    def bounding_box(self):
        r = self.radius
        return ((-r, -r, -r), (r, r, r))
```

**Component stub** (`litematica/cli/main.py:239-253`):

```python
"""Stub component: {name}."""

from dataclasses import dataclass
from ..core.component import Component, BuildContext

@dataclass
class {name}(Component):
    """TODO: describe what this component contributes to a scene."""

    def build(self, ctx: BuildContext) -> None:
        # TODO: place blocks via ctx.set((x, y, z), "minecraft:stone")
        pass
```

### Safety Guard

```python
if out_path.exists():
    raise SystemExit(f"Refusing to overwrite existing file: {out_path}")
```

**Source:** `litematica/cli/main.py:285-286`

The parent directory is created with `mkdir(parents=True, exist_ok=True)` if it does
not exist.

### Exit Codes

| Code | Condition |
|---|---|
| `0` | File written successfully |
| `1` | Name is not PascalCase, or target file already exists |

### Examples

```bash
# Scaffold a new shape
python -m litematica new shape SpiralRamp
# Writes: litematica/shapes/spiral_ramp.py

# Scaffold a component to a custom path
python -m litematica new component BeaconArray -o src/my_components/beacon_array.py

# PascalCase enforced
python -m litematica new shape spiral_ramp
# Error: Name must be PascalCase (got 'spiral_ramp')
```

---

## `preview` — Render Top-Down PNG

**Handler:** `run_preview_command()` — `litematica/cli/main.py:290-315`

Renders a top-down orthographic PNG of a scene. Requires the `[preview]` extra.

### Arguments

| Argument | Required | Description |
|---|---|---|
| `file` | yes (positional) | Scene YAML or JSON file. |
| `-o / --output` | no | Output PNG path. Default: `<scene_base>.png` (same directory and base name as the input file). |

**Source:** `litematica/cli/main.py:103-110`

### Dependency Check

```python
try:
    from ..preview import render_top_down
except ImportError as exc:
    raise SystemExit(
        "Preview support is not yet installed. "
        "Install the [preview] extra: pip install 'litematica-framework[preview]'"
    ) from exc
```

**Source:** `litematica/cli/main.py:292-298`

If the `litematica.preview` module is absent (i.e. the `[preview]` extra has not
been installed), the command exits with code `1` and a human-readable install
instruction. No `.png` file is written.

### File Format Detection

Same rule as the `scene` subcommand: extension-based, with a YAML-first fallback for
unrecognised extensions.

### Output Path Derivation

```python
output = args.output or (path.rsplit(".", 1)[0] + ".png")
```

`examples/scenes/fantasy/tower.yaml` → `examples/scenes/fantasy/tower.png`

**Source:** `litematica/cli/main.py:313`

### Exit Codes

| Code | Condition |
|---|---|
| `0` | PNG written successfully |
| `1` | `litematica.preview` not installed, scene file not found, or parse error |

### Examples

```bash
# Preview with auto-derived output path
python -m litematica preview examples/scenes/medieval/tower.yaml

# Preview with explicit output path
python -m litematica preview my_scene.yaml -o /tmp/preview.png
```

**Python equivalent:**

```python
from litematica.preview import render_top_down
from litematica.scene.scene import Scene

scene = Scene.load_yaml("my_scene.yaml")
render_top_down(scene, "my_scene.png")
```

---

## Quick Reference Table

| Subcommand | Positional args | Key optional args | Requires litemapy | Requires pyyaml | Requires preview extra |
|---|---|---|---|---|---|
| `<shape>` | — | `--preset`, `-o`, `--seed`, `--shell-thickness` | yes | no | no |
| `scene` | `file` | `-o` | yes | for .yaml | no |
| `presets` | — | — | no | no | no |
| `info` | `file` | — | yes | no | no |
| `list` | `kind` (optional) | — | no | no | no |
| `new` | `kind`, `name` | `-o` | no | no | no |
| `preview` | `file` | `-o` | no | for .yaml | yes |
