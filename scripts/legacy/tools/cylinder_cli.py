#!/usr/bin/env python3
"""
Standalone CLI for generating cylinder schematics.

Usage:
    python tools/cylinder_cli.py --radius 5 --height 20 --preset industrial
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from litematica.shapes import Cylinder
from litematica.cli.base import add_shape_arguments, add_common_arguments, run_shape_cli


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a cylinder Litematica schematic.",
    )
    add_shape_arguments(parser, Cylinder)
    add_common_arguments(parser)
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    try:
        run_shape_cli(Cylinder, args)
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
