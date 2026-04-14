"""
Capsule shape implementation.

A capsule is a cylinder with hemispherical caps at both ends.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Capsule(BaseShape):
    """
    A capsule (cylinder with hemispherical caps) centered at origin, aligned with Y axis.

    The capsule is defined by a cylindrical section of the specified height,
    with hemispherical caps of the specified radius at each end.
    Total height = height + 2*radius

    Parameters:
        radius: Radius of the capsule
        height: Height of the cylindrical section (not including caps)
    """

    shape_name: ClassVar[str] = "capsule"
    shape_description: ClassVar[str] = "Capsule (cylinder with rounded caps) along Y axis"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of the capsule",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Height of cylindrical section (total height = height + 2*radius)",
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

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to capsule surface.

        The capsule is a line segment (the axis) plus a radius.
        We find the closest point on the line segment, then subtract the radius.
        """
        x, y, z = point

        # Endpoints of the central axis along Y
        half_height = self.height / 2.0

        # Vector from bottom endpoint (0, -half_height, 0) to point
        pa_x = x
        pa_y = y + half_height
        pa_z = z

        # Project onto the axis (which has length = height along Y)
        # t = 0 is bottom endpoint, t = 1 is top endpoint
        if self.height > 0:
            t = max(0.0, min(1.0, pa_y / self.height))
        else:
            t = 0.5

        # Closest point on the axis to the query point
        closest_x = pa_x
        closest_y = pa_y - self.height * t
        closest_z = pa_z

        # Distance from point to axis
        dist_to_axis = math.sqrt(
            closest_x * closest_x + closest_y * closest_y + closest_z * closest_z
        )

        # Subtract radius to get signed distance
        return dist_to_axis - self.radius

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized capsule SDF (Y-axis aligned)."""
        half_h = self.height / 2.0

        # Shift so bottom cap center is at origin along Y
        pa_y = points[:, 1] + half_h

        # Clamp projection parameter t to [0, 1]
        t = np.clip(pa_y / self.height, 0.0, 1.0)

        # Closest point on the segment (in the shifted frame)
        closest_x = points[:, 0]
        closest_y = pa_y - self.height * t
        closest_z = points[:, 2]

        dist_to_axis = np.sqrt(closest_x ** 2 + closest_y ** 2 + closest_z ** 2)
        return dist_to_axis - self.radius

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        r = self.radius
        half_h = self.height / 2.0

        # Total height includes the hemispherical caps
        return ((-r, -half_h - r, -r), (r, half_h + r, r))

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "capsule",
            "radius": self.radius,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Capsule":
        """Deserialize from dictionary."""
        return cls(
            radius=data["radius"],
            height=data["height"],
        )
