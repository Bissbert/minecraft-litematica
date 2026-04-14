#!/usr/bin/env python3
"""
Standalone CLI for building schematics from scene files.

Usage:
    python tools/scene_cli.py examples/castle.yaml -o castle.litematic
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build Litematica schematic from scene file (YAML/JSON).",
    )
    parser.add_argument(
        "file",
        help="Path to scene file (YAML or JSON)",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Output .litematic file name (default: derived from input)",
    )
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    try:
        from litematica.scene import load_scene_yaml, load_scene_json
        from litematica.export import export_scene

        path = args.file

        # Load scene based on extension
        if path.endswith((".yaml", ".yml")):
            scene = load_scene_yaml(path)
        elif path.endswith(".json"):
            scene = load_scene_json(path)
        else:
            try:
                scene = load_scene_yaml(path)
            except Exception:
                scene = load_scene_json(path)

        # Determine output
        output = args.output
        if output is None:
            if "." in path:
                output = path.rsplit(".", 1)[0] + ".litematic"
            else:
                output = path + ".litematic"

        export_scene(scene, output)
        return 0

    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
