"""
Import/read support for Litematica .litematic files.

Use :func:`load_litematic` to load a .litematic file as a
:class:`~litematica.scene.scene.Scene`.
"""

from .litematic import load_litematic

__all__ = ["load_litematic"]
