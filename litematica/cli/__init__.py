"""
Command-line interface for the litematica framework.

Provides a unified CLI with subcommands for each shape type,
plus a scene command for building from YAML/JSON files.
"""

from .main import main, create_parser

__all__ = ["main", "create_parser"]
