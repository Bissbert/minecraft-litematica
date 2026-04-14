#!/usr/bin/env python3
"""
Standalone CLI for generating sphere schematics.

Usage:
    python tools/sphere_cli.py --radius 15 --preset frozen_spire
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from litematica.shapes import Sphere
from litematica.cli.base import add_shape_arguments, add_common_arguments, run_shape_cli


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a sphere Litematica schematic.",
    )
    add_shape_arguments(parser, Sphere)
    add_common_arguments(parser)
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    try:
        run_shape_cli(Sphere, args)
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
