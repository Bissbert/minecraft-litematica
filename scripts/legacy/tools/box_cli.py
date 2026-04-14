#!/usr/bin/env python3
"""
Standalone CLI for generating box schematics.

Usage:
    python tools/box_cli.py --width 10 --height 5 --depth 10 --preset normal_city
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from litematica.shapes import Box
from litematica.cli.base import add_shape_arguments, add_common_arguments, run_shape_cli


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a box Litematica schematic.",
    )
    add_shape_arguments(parser, Box)
    add_common_arguments(parser)
    return parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    try:
        run_shape_cli(Box, args)
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
