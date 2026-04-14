"""
Shape primitives for the litematica framework.

Each shape is defined using a Signed Distance Function (SDF)
and can be voxelized into Minecraft blocks.
"""

from .torus import Torus
from .sphere import Sphere
from .cylinder import Cylinder
from .box import Box
from .cone import Cone
from .pyramid import Pyramid
from .ellipsoid import Ellipsoid
from .capsule import Capsule
from .plane import Plane
from .helix import Helix
from .dome import Dome
from .crenellated_cylinder import CrenellatedCylinder
from .curved_roof import CurvedRoof
from .crystal_cluster import CrystalCluster
from .sweep import Sweep, Loft, Path
from .heightmap import HeightmapShape

# Registry of all available shapes for CLI generation and serialization
SHAPE_REGISTRY = {
    "torus": Torus,
    "sphere": Sphere,
    "cylinder": Cylinder,
    "box": Box,
    "cone": Cone,
    "pyramid": Pyramid,
    "ellipsoid": Ellipsoid,
    "capsule": Capsule,
    "plane": Plane,
    "helix": Helix,
    "dome": Dome,
    "crenellated_cylinder": CrenellatedCylinder,
    "curved_roof": CurvedRoof,
    "crystal_cluster": CrystalCluster,
    # Workstream C additions
    "sweep": Sweep,
    "loft": Loft,
    "heightmap": HeightmapShape,
}

__all__ = [
    "Torus",
    "Sphere",
    "Cylinder",
    "Box",
    "Cone",
    "Pyramid",
    "Ellipsoid",
    "Capsule",
    "Plane",
    "Helix",
    "Dome",
    "CrenellatedCylinder",
    "CurvedRoof",
    "CrystalCluster",
    "SHAPE_REGISTRY",
    # Workstream C additions
    "Sweep",
    "Loft",
    "Path",
    "HeightmapShape",
]
