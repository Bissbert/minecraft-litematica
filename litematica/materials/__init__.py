"""
Material presets for block selection.

Provides texture presets migrated from the original textures.py,
now using the Material system for better composability.

Also re-exports the smart material classes from :mod:`litematica.materials.smart`:

- :class:`LayeredMaterial` — top / side / bottom based on surface normal Y
- :class:`SlopeAwareMaterial` — full block / stair / slab based on slope angle
- :class:`SeamComponent` — pass-1 component that adds corner and edge trim
"""

from .presets import (
    PRESETS,
    get_preset,
    list_presets,
    normalise_preset_name,
)
from .smart import LayeredMaterial, SlopeAwareMaterial, SeamComponent

__all__ = [
    "PRESETS",
    "get_preset",
    "list_presets",
    "normalise_preset_name",
    "LayeredMaterial",
    "SlopeAwareMaterial",
    "SeamComponent",
]
