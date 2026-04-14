"""Core abstractions for the litematica framework."""

from .types import Vec3, Vec3Int
from .shape import BaseShape, ShapeParameter
from .transform import Transform
from .material import Material, WeightedBlockMaterial

__all__ = [
    "Vec3",
    "Vec3Int",
    "BaseShape",
    "ShapeParameter",
    "Transform",
    "Material",
    "WeightedBlockMaterial",
]
