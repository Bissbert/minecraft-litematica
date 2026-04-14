"""
Main CLI entry point with subcommands for each shape.

Usage:
    python -m litematica torus --major-radius 10 --minor-radius 3
    python -m litematica sphere --radius 15 --preset ruins
    python -m litematica scene examples/castle.yaml
"""

import argparse
import sys

from ..shapes import SHAPE_REGISTRY
from .base import add_shape_arguments, add_common_arguments, run_shape_cli


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="litematica",
        description="Litematica schematic generation framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m litematica torus --major-radius 10 --minor-radius 3 --preset ruins
  python -m litematica sphere --radius 15 --shell-thickness 2 -o planet.litematic
  python -m litematica scene examples/castle.yaml -o castle.litematic

Use 'litematica <command> --help' for more information about a command.
""",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Add subcommand for each shape
    for shape_name, shape_class in SHAPE_REGISTRY.items():
        shape_parser = subparsers.add_parser(
            shape_name,
            help=shape_class.shape_description,
            description=shape_class.shape_description,
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        add_shape_arguments(shape_parser, shape_class)
        add_common_arguments(shape_parser)

    # Add scene subcommand
    scene_parser = subparsers.add_parser(
        "scene",
        help="Build schematic from scene file (YAML/JSON)",
        description="Load a scene definition from YAML or JSON file and export to .litematic",
    )
    scene_parser.add_argument(
        "file",
        help="Path to scene file (YAML or JSON)",
    )
    scene_parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Output .litematic file name (default: derived from input)",
    )

    # Add list-presets command
    presets_parser = subparsers.add_parser(
        "presets",
        help="List available texture presets",
    )

    # info: inspect an existing .litematic file
    info_parser = subparsers.add_parser(
        "info",
        help="Print region size, block count, and palette for a .litematic file",
    )
    info_parser.add_argument("file", help="Path to .litematic file")

    # list: enumerate registry contents
    list_parser = subparsers.add_parser(
        "list",
        help="List available shapes, materials, or components",
    )
    list_parser.add_argument(
        "kind",
        nargs="?",
        choices=("shapes", "materials", "components", "all"),
        default="all",
        help="Which registry to print (default: all)",
    )

    # new: scaffold a new shape or component file
    new_parser = subparsers.add_parser(
        "new",
        help="Scaffold a new shape or component module",
    )
    new_parser.add_argument("kind", choices=("shape", "component"))
    new_parser.add_argument("name", help="ClassName for the new module (PascalCase)")
    new_parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output file path (default: under litematica/{shapes,components}/<snake>.py)",
    )

    # preview: render a top-down PNG of a scene (requires workstream E + Pillow)
    preview_parser = subparsers.add_parser(
        "preview",
        help="Render a top-down PNG preview of a scene file",
    )
    preview_parser.add_argument("file", help="Scene YAML/JSON file")
    preview_parser.add_argument(
        "-o", "--output", default=None, help="Output PNG path (default: <scene>.png)"
    )

    return parser


def run_scene_command(args: argparse.Namespace) -> None:
    """Execute the scene subcommand."""
    from ..scene import load_scene_yaml, load_scene_json

    path = args.file

    # Load scene based on file extension
    if path.endswith((".yaml", ".yml")):
        scene = load_scene_yaml(path)
    elif path.endswith(".json"):
        scene = load_scene_json(path)
    else:
        # Try YAML first, then JSON
        try:
            scene = load_scene_yaml(path)
        except Exception:
            scene = load_scene_json(path)

    # Determine output path
    output = args.output
    if output is None:
        # Derive from input path
        if "." in path:
            output = path.rsplit(".", 1)[0] + ".litematic"
        else:
            output = path + ".litematic"

    # Export
    from ..export import export_scene
    export_scene(scene, output)


def run_presets_command() -> None:
    """Execute the presets subcommand."""
    from ..materials import list_presets
    list_presets()


def run_info_command(args: argparse.Namespace) -> None:
    """Print region sizes and palette stats for a .litematic file."""
    from litemapy import Schematic

    schem = Schematic.load(args.file)
    print(f"File: {args.file}")
    print(f"Author: {schem.author or '<unknown>'}    Name: {schem.name or '<unknown>'}")
    print(f"Regions: {len(schem.regions)}")
    total_blocks = 0
    for region_name, region in schem.regions.items():
        w, h, d = abs(region.width), abs(region.height), abs(region.length)
        volume = w * h * d
        non_air = sum(
            1
            for x, y, z in region.allblockpos()
            if region.getblock(x, y, z).id != "minecraft:air"
        )
        total_blocks += non_air
        print(
            f"  - {region_name}: {w}x{h}x{d} ({volume} cells, "
            f"{non_air} non-air, {len(region.palette)} palette entries)"
        )
    print(f"Total non-air blocks: {total_blocks}")


def run_list_command(args: argparse.Namespace) -> None:
    """Print contents of the shape / material / component registries."""
    kind = args.kind

    if kind in ("shapes", "all"):
        print("Shapes:")
        for name, cls in sorted(SHAPE_REGISTRY.items()):
            doc = (cls.shape_description or "").strip().splitlines()[0] if getattr(
                cls, "shape_description", None
            ) else ""
            print(f"  {name:<24} {doc}")

    if kind in ("materials", "all"):
        print("Materials:")
        try:
            from ..materials import PRESETS  # type: ignore
            names = sorted(PRESETS.keys())
        except Exception:
            names = []
        if not names:
            from ..materials import list_presets
            list_presets()
        else:
            for n in names:
                print(f"  {n}")

    if kind in ("components", "all"):
        print("Components:")
        try:
            from ..core.component import COMPONENT_REGISTRY  # type: ignore
            for name in sorted(COMPONENT_REGISTRY.keys()):
                print(f"  {name}")
        except Exception:
            print("  (component registry not yet available)")


_SHAPE_TEMPLATE = '''"""Stub shape: {name}."""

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
'''

_COMPONENT_TEMPLATE = '''"""Stub component: {name}."""

from dataclasses import dataclass

from ..core.component import Component, BuildContext


@dataclass
class {name}(Component):
    """TODO: describe what this component contributes to a scene."""

    def build(self, ctx: BuildContext) -> None:
        # TODO: place blocks via ctx.set((x, y, z), "minecraft:stone")
        pass
'''


def _to_snake_case(name: str) -> str:
    out: list[str] = []
    for i, ch in enumerate(name):
        if ch.isupper() and i > 0 and not name[i - 1].isupper():
            out.append("_")
        out.append(ch.lower())
    return "".join(out)


def run_new_command(args: argparse.Namespace) -> None:
    """Scaffold a new shape or component module."""
    from pathlib import Path

    name = args.name
    if not name or not name[0].isupper():
        raise SystemExit(f"Name must be PascalCase (got {name!r})")

    snake = _to_snake_case(name)

    if args.kind == "shape":
        body = _SHAPE_TEMPLATE.format(name=name)
        default_dir = Path(__file__).resolve().parent.parent / "shapes"
    else:
        body = _COMPONENT_TEMPLATE.format(name=name)
        default_dir = Path(__file__).resolve().parent.parent / "components"

    out_path = Path(args.output) if args.output else default_dir / f"{snake}.py"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        raise SystemExit(f"Refusing to overwrite existing file: {out_path}")
    out_path.write_text(body)
    print(f"Scaffolded {args.kind} {name} -> {out_path}")


def run_preview_command(args: argparse.Namespace) -> None:
    """Render a top-down PNG preview of a scene file."""
    try:
        from ..preview import render_top_down  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "Preview support is not yet installed. "
            "Install the [preview] extra: pip install 'litematica-framework[preview]'"
        ) from exc

    from ..scene import load_scene_yaml, load_scene_json

    path = args.file
    if path.endswith((".yaml", ".yml")):
        scene = load_scene_yaml(path)
    elif path.endswith(".json"):
        scene = load_scene_json(path)
    else:
        try:
            scene = load_scene_yaml(path)
        except Exception:
            scene = load_scene_json(path)

    output = args.output or (path.rsplit(".", 1)[0] + ".png")
    render_top_down(scene, output)
    print(f"Wrote {output}")


def main(argv: list[str] | None = None) -> int:
    """
    Main entry point for the CLI.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:])

    Returns:
        Exit code (0 for success)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 1

    try:
        if args.command == "scene":
            run_scene_command(args)
        elif args.command == "presets":
            run_presets_command()
        elif args.command == "info":
            run_info_command(args)
        elif args.command == "list":
            run_list_command(args)
        elif args.command == "new":
            run_new_command(args)
        elif args.command == "preview":
            run_preview_command(args)
        else:
            # Shape command
            shape_class = SHAPE_REGISTRY.get(args.command)
            if shape_class is None:
                print(f"Unknown command: {args.command}")
                return 1
            run_shape_cli(shape_class, args)

        return 0

    except KeyboardInterrupt:
        print("\nInterrupted")
        return 130
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
