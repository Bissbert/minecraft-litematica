"""
Torus (donut) shape implementation.

A torus is defined by:
- major_radius (R): Distance from center to tube center
- minor_radius (r): Radius of the tube

The torus lies in the XZ plane with the Y axis going through the hole.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Torus(BaseShape):
    """
    A torus (donut) shape.

    Parameters:
        major_radius: Distance from the center to the tube center (R)
        minor_radius: Radius of the tube (r)

    The torus is centered at the origin, lying in the XZ plane.
    """

    shape_name: ClassVar[str] = "torus"
    shape_description: ClassVar[str] = "Torus (donut) with major and minor radii"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="major_radius",
            param_type=float,
            description="Distance from center to tube center",
            min_value=0.1,
        ),
        ShapeParameter(
            name="minor_radius",
            param_type=float,
            description="Radius of the tube",
            min_value=0.1,
        ),
    ]

    major_radius: float
    minor_radius: float

    def __post_init__(self):
        """Validate parameters."""
        if self.major_radius <= 0:
            raise ValueError("major_radius must be positive")
        if self.minor_radius <= 0:
            raise ValueError("minor_radius must be positive")
        if self.minor_radius >= self.major_radius:
            raise ValueError("minor_radius must be less than major_radius")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to torus surface.

        The torus SDF: sqrt((sqrt(x² + z²) - R)² + y²) - r
        """
        x, y, z = point
        # Project onto XZ plane and find distance to major circle
        q = math.sqrt(x * x + z * z) - self.major_radius
        # Distance to torus surface
        return math.sqrt(q * q + y * y) - self.minor_radius

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized torus SDF (lying in XZ plane)."""
        # Distance from Y-axis in XZ plane, minus major radius
        q = np.sqrt(points[:, 0] ** 2 + points[:, 2] ** 2) - self.major_radius
        return np.sqrt(q ** 2 + points[:, 1] ** 2) - self.minor_radius

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        extent_xz = self.major_radius + self.minor_radius
        extent_y = self.minor_radius
        return (
            (-extent_xz, -extent_y, -extent_xz),
            (extent_xz, extent_y, extent_xz),
        )

    @classmethod
    def from_outer_thickness(cls, outer_radius: float, thickness: float) -> "Torus":
        """
        Alternative constructor using outer radius and thickness.

        This matches the interface of the original tauroid_litematic.py:
        - outer_radius: Distance from center to outside of tube
        - thickness: Diameter of the tube

        Args:
            outer_radius: Distance from center to outer edge
            thickness: Tube diameter

        Returns:
            Torus instance
        """
        if thickness <= 0:
            raise ValueError("thickness must be positive")
        if outer_radius <= thickness / 2:
            raise ValueError("outer_radius must be greater than thickness/2")

        minor_radius = thickness / 2.0
        major_radius = outer_radius - minor_radius
        return cls(major_radius=major_radius, minor_radius=minor_radius)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "torus",
            "major_radius": self.major_radius,
            "minor_radius": self.minor_radius,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Torus":
        """Deserialize from dictionary."""
        return cls(
            major_radius=data["major_radius"],
            minor_radius=data["minor_radius"],
        )
