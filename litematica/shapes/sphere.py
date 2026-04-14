"""
Sphere shape implementation.

A sphere is the simplest 3D primitive, defined only by its radius.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Sphere(BaseShape):
    """
    A sphere centered at the origin.

    Parameters:
        radius: Radius of the sphere
    """

    shape_name: ClassVar[str] = "sphere"
    shape_description: ClassVar[str] = "Sphere with configurable radius"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of the sphere",
            min_value=0.1,
        ),
    ]

    radius: float

    def __post_init__(self):
        """Validate parameters."""
        if self.radius <= 0:
            raise ValueError("radius must be positive")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to sphere surface.

        The sphere SDF: sqrt(x² + y² + z²) - r
        """
        x, y, z = point
        return math.sqrt(x * x + y * y + z * z) - self.radius

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized sphere SDF: ||p|| - r."""
        return np.linalg.norm(points, axis=1) - self.radius

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        r = self.radius
        return ((-r, -r, -r), (r, r, r))

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "sphere",
            "radius": self.radius,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Sphere":
        """Deserialize from dictionary."""
        return cls(radius=data["radius"])
