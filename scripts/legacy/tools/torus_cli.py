#!/usr/bin/env python3
"""
Standalone CLI for generating torus schematics.

This provides the same functionality as:
    python -m litematica torus ...

Usage:
    python tools/torus_cli.py --major-radius 10 --minor-radius 3 --preset ruins
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from litematica.shapes import Torus
from litematica.cli.base import add_shape_arguments, add_common_arguments, run_shape_cli


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a torus (donut) Litematica schematic.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add_shape_arguments(parser, Torus)
    add_common_arguments(parser)
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    try:
        run_shape_cli(Torus, args)
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
