"""
Litematica Schematic Generation Framework

A composable framework for creating Minecraft Litematica schematics with:
- SDF-based shape primitives (torus, sphere, cylinder, box)
- CSG operations (union, intersection, difference)
- Scene composition with YAML/JSON serialization
- Material/texture preset system
"""

from .core.types import AIR, BlockLike, BlockState, Vec3, Vec3Int, to_block_state
from .core.shape import BaseShape, ShapeParameter
from .core.transform import Transform
from .core.material import Material, WeightedBlockMaterial
from .core.component import (
    BuildContext,
    Component,
    FunctionComponent,
    ShapeComponent,
)

from .shapes import Torus, Sphere, Cylinder, Box, SHAPE_REGISTRY
from .operations import Union, Intersection, Difference, translate, rotate_x, rotate_y, rotate_z
from .scene import Scene, SceneElement
from .materials import get_preset, list_presets, PRESETS

__version__ = "0.1.0"

__all__ = [
    # Types
    "AIR",
    "BlockLike",
    "BlockState",
    "Vec3",
    "Vec3Int",
    "to_block_state",
    # Core
    "BaseShape",
    "BuildContext",
    "Component",
    "FunctionComponent",
    "ShapeComponent",
    "ShapeParameter",
    "Transform",
    "Material",
    "WeightedBlockMaterial",
    # Shapes
    "Torus",
    "Sphere",
    "Cylinder",
    "Box",
    "SHAPE_REGISTRY",
    # Operations
    "Union",
    "Intersection",
    "Difference",
    "translate",
    "rotate_x",
    "rotate_y",
    "rotate_z",
    # Scene
    "Scene",
    "SceneElement",
    # Materials
    "get_preset",
    "list_presets",
    "PRESETS",
]
