"""
Dome shape implementation.

A dome is a half-ellipsoid with a flat base at y=0.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Dome(BaseShape):
    """
    A dome (half-ellipsoid) with flat base at y=0, centered at origin.

    The dome is the upper half of an ellipsoid, cut by a horizontal plane at y=0.
    It's useful for creating dome structures, igloos, or rounded roofs.

    Parameters:
        radius: Radius of the dome base (in XZ plane)
        height: Height of the dome (Y semi-axis)
    """

    shape_name: ClassVar[str] = "dome"
    shape_description: ClassVar[str] = "Dome (half-ellipsoid) with flat base"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of dome base (XZ plane)",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Height of dome (Y semi-axis)",
            min_value=0.1,
        ),
    ]

    radius: float
    height: float

    def __post_init__(self):
        """Validate parameters."""
        if self.radius <= 0:
            raise ValueError("radius must be positive")
        if self.height <= 0:
            raise ValueError("height must be positive")

    def _ellipsoid_sdf(self, point: Vec3) -> float:
        """
        Compute approximate SDF for an ellipsoid.

        This is an approximation that works well for voxelization.
        """
        x, y, z = point

        # Normalize by semi-axes
        px = x / self.radius
        py = y / self.height
        pz = z / self.radius

        # Distance in normalized space
        k = math.sqrt(px * px + py * py + pz * pz)

        if k < 1e-10:
            # Point at center
            return -min(self.radius, self.height)

        # Scale back to world space
        return (k - 1.0) * min(self.radius, self.height)

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to dome surface.

        The dome is the intersection of:
        1. An ellipsoid (radius, height, radius)
        2. A half-space (y >= 0)

        We use CSG intersection: max(ellipsoid_sdf, plane_sdf)
        """
        x, y, z = point

        # Ellipsoid SDF
        ellipsoid_dist = self._ellipsoid_sdf(point)

        # Plane SDF (y >= 0, everything below y=0 is outside)
        # The plane has normal pointing down (0, -1, 0) at y=0
        # So the SDF is: -y (negative y means inside/above the plane)
        plane_dist = -y

        # Intersection: inside dome only if inside both ellipsoid AND above plane
        # CSG intersection uses max()
        return max(ellipsoid_dist, plane_dist)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized dome SDF: intersection of ellipsoid with y>=0 half-space."""
        scale = min(self.radius, self.height)

        # Ellipsoid SDF approximation
        normalized = points / np.array([self.radius, self.height, self.radius])
        k = np.linalg.norm(normalized, axis=1)
        # Avoid divide-by-zero at origin; at k≈0, sdf → -scale
        ellipsoid_dist = (k - 1.0) * scale

        # Plane SDF: -y (inside dome when y >= 0)
        plane_dist = -points[:, 1]

        return np.maximum(ellipsoid_dist, plane_dist)

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        r = self.radius
        h = self.height
        # Dome extends from y=0 to y=height
        return ((-r, 0, -r), (r, h, r))

    @classmethod
    def hemisphere(cls, radius: float) -> "Dome":
        """
        Create a perfect hemisphere (radius = height).

        Args:
            radius: Radius of the hemisphere

        Returns:
            Dome with radius = height
        """
        return cls(radius=radius, height=radius)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "dome",
            "radius": self.radius,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Dome":
        """Deserialize from dictionary."""
        return cls(
            radius=data["radius"],
            height=data["height"],
        )
