# CLI — Overview

> **Diataxis type:** Reference

**Source:** `litematica/cli/__init__.py`, `litematica/cli/main.py`, `litematica/cli/base.py`

The Litematica framework ships a unified command-line interface accessible via
`python -m litematica` (or the `litematica` entry-point if installed). It is built
on top of `argparse` with a subcommand-per-shape auto-generation pattern.

---

## Entry Point

```bash
python -m litematica [subcommand] [arguments]
```

The `__main__.py` module calls `litematica.cli.main()`. The `main()` function
parses arguments, dispatches to the appropriate handler, and returns an integer
exit code.

**Source:** `litematica/cli/main.py:318-367`

---

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Error (invalid arguments, missing file, unknown command, export failure) |
| `130` | `KeyboardInterrupt` (user pressed Ctrl+C) |

**Source:** `litematica/cli/main.py:356-363`

---

## Available Subcommands

| Subcommand | Description |
|---|---|
| `<shape>` | Auto-generated for each shape in `SHAPE_REGISTRY` (17 shapes) |
| `scene` | Build a `.litematic` from a YAML or JSON scene file |
| `presets` | List available material presets |
| `info` | Inspect a `.litematic` file: regions, block counts, palette |
| `list` | List registered shapes, materials, and/or components |
| `new` | Scaffold a new shape or component module |
| `preview` | Render a top-down PNG preview of a scene file |

See [subcommands.md](./subcommands.md) for full argument documentation and examples.

---

## Parser Architecture

```mermaid
flowchart TB
    main["main(argv)"]
    cp["create_parser()"]
    root["ArgumentParser\nprog='litematica'"]
    sub["subparsers\n(dest='command')"]
    shapes["shape subparsers\n(one per SHAPE_REGISTRY entry)\nadd_shape_arguments()\nadd_common_arguments()"]
    scene_p["'scene' subparser\n--file, -o/--output"]
    presets_p["'presets' subparser"]
    info_p["'info' subparser\n--file"]
    list_p["'list' subparser\nkind: shapes|materials|components|all"]
    new_p["'new' subparser\nkind: shape|component\nname, -o/--output"]
    preview_p["'preview' subparser\n--file, -o/--output"]

    dispatch["main() dispatch\nif command == 'scene' -> run_scene_command\nelif command == 'presets' -> run_presets_command\nelif command == 'info' -> run_info_command\nelif command == 'list' -> run_list_command\nelif command == 'new' -> run_new_command\nelif command == 'preview' -> run_preview_command\nelse -> run_shape_cli(SHAPE_REGISTRY[command], args)"]

    main --> cp
    cp --> root
    root --> sub
    sub --> shapes
    sub --> scene_p
    sub --> presets_p
    sub --> info_p
    sub --> list_p
    sub --> new_p
    sub --> preview_p
    main --> dispatch
```

_The `create_parser` function iterates `SHAPE_REGISTRY` at import time and registers
one subparser per shape. Evidence: `litematica/cli/main.py:36-44`._

---

## Public API

```python
# litematica/cli/__init__.py
from .main import main, create_parser

__all__ = ["main", "create_parser"]
```

`create_parser()` returns the fully constructed `ArgumentParser`. It is exported for
use in testing and documentation generation.

`main(argv=None)` is the entry point. When `argv` is `None`, it reads `sys.argv[1:]`.

---

## Auto-Generated Shape Subcommands

For every entry in `SHAPE_REGISTRY`, `create_parser` calls:

```python
shape_parser = subparsers.add_parser(shape_name, help=shape_class.shape_description, ...)
add_shape_arguments(shape_parser, shape_class)
add_common_arguments(shape_parser)
```

`add_shape_arguments` converts each `ShapeParameter` in `shape_class.parameters` to
an `argparse` argument named `--{param.name.replace('_', '-')}`. Parameters with
`default=None` are marked `required=True`.

`add_common_arguments` adds four argument groups to every shape subcommand:

| Group | Arguments |
|---|---|
| `transform` | `--translate X Y Z`, `--rotate-x`, `--rotate-y`, `--rotate-z` |
| `material` | `--preset`, `--list-presets` |
| `shell` | `--shell-thickness` |
| `output` | `-o/--output`, `--name`, `--author`, `--description`, `--seed` |

**Source:** `litematica/cli/base.py:41-133`

---

## Audience Reading Paths

**[Developer]** Read [subcommands.md](./subcommands.md) for argument details on each
subcommand, then `litematica/cli/base.py` to understand how `ShapeParameter` metadata
drives argument generation.

**[Operations]** The `scene` subcommand is the primary operational interface: author
YAML scene files and invoke `python -m litematica scene` in CI or build scripts. The
`info` subcommand is useful for inspecting produced files without loading Minecraft.

**[Architecture]** The auto-generation pattern (`SHAPE_REGISTRY → subparser per
shape`) means new shapes are instantly available in the CLI with no manual wiring.
The `--seed` collision guard in `base.py` (see [subcommands.md](./subcommands.md))
is the only special case in this otherwise mechanical process.
