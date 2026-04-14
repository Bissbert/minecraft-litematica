"""
Ellipsoid shape implementation.

An ellipsoid is a generalization of a sphere with three independent radii.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Ellipsoid(BaseShape):
    """
    An ellipsoid centered at the origin with three independent radii.

    This is a generalization of a sphere, allowing different radii along each axis.
    Useful for creating organic shapes, stretched spheres, and dome-like structures.

    Parameters:
        radius_x: Radius along X axis
        radius_y: Radius along Y axis
        radius_z: Radius along Z axis
    """

    shape_name: ClassVar[str] = "ellipsoid"
    shape_description: ClassVar[str] = "Ellipsoid with three independent radii"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius_x",
            param_type=float,
            description="Radius along X axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="radius_y",
            param_type=float,
            description="Radius along Y axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="radius_z",
            param_type=float,
            description="Radius along Z axis",
            min_value=0.1,
        ),
    ]

    radius_x: float
    radius_y: float
    radius_z: float

    def __post_init__(self):
        """Validate parameters."""
        if self.radius_x <= 0:
            raise ValueError("radius_x must be positive")
        if self.radius_y <= 0:
            raise ValueError("radius_y must be positive")
        if self.radius_z <= 0:
            raise ValueError("radius_z must be positive")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to ellipsoid surface.

        This uses an approximation: normalize the point by the radii,
        then compute the distance to a unit sphere. This is not a perfect SDF
        but works well for voxelization purposes.

        The formula: length(p / radii) - 1, scaled by minimum radius.
        """
        x, y, z = point

        # Normalize by radii
        nx = x / self.radius_x
        ny = y / self.radius_y
        nz = z / self.radius_z

        # Distance to unit sphere in normalized space
        norm_dist = math.sqrt(nx * nx + ny * ny + nz * nz) - 1.0

        # Scale back to world space using minimum radius for better approximation
        scale = min(self.radius_x, self.radius_y, self.radius_z)
        return norm_dist * scale

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized ellipsoid SDF approximation."""
        radii = np.array([self.radius_x, self.radius_y, self.radius_z])
        normalized = points / radii
        norm_dist = np.linalg.norm(normalized, axis=1) - 1.0
        scale = min(self.radius_x, self.radius_y, self.radius_z)
        return norm_dist * scale

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        return (
            (-self.radius_x, -self.radius_y, -self.radius_z),
            (self.radius_x, self.radius_y, self.radius_z),
        )

    @classmethod
    def sphere_from_ellipsoid(cls, radius: float) -> "Ellipsoid":
        """Create a sphere using equal radii (for compatibility)."""
        return cls(radius_x=radius, radius_y=radius, radius_z=radius)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "ellipsoid",
            "radius_x": self.radius_x,
            "radius_y": self.radius_y,
            "radius_z": self.radius_z,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Ellipsoid":
        """Deserialize from dictionary."""
        return cls(
            radius_x=data["radius_x"],
            radius_y=data["radius_y"],
            radius_z=data["radius_z"],
        )
