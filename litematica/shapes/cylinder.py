"""
Cylinder shape implementation.

A cylinder is defined by radius and height, oriented along the Y axis.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Cylinder(BaseShape):
    """
    A cylinder oriented along the Y axis, centered at the origin.

    Parameters:
        radius: Radius of the cylinder
        height: Height of the cylinder (extends from -height/2 to +height/2)
    """

    shape_name: ClassVar[str] = "cylinder"
    shape_description: ClassVar[str] = "Cylinder along Y axis with radius and height"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of the cylinder",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Height of the cylinder",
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
        Compute signed distance to finite cylinder surface.

        This is the SDF for a capped cylinder:
        - d_radial: distance to infinite cylinder surface
        - d_axial: distance to caps
        Combined for a finite cylinder.
        """
        x, y, z = point
        half_h = self.height / 2.0

        # Distance to infinite cylinder surface (in XZ plane)
        d_radial = math.sqrt(x * x + z * z) - self.radius

        # Distance to caps (along Y axis)
        d_axial = abs(y) - half_h

        # Combine for finite cylinder SDF
        # Outside: use distance to nearest edge
        outside = math.sqrt(max(d_radial, 0) ** 2 + max(d_axial, 0) ** 2)
        # Inside: negative of distance to nearest surface
        inside = min(max(d_radial, d_axial), 0)

        return outside + inside

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized finite cylinder SDF (Y-axis aligned)."""
        half_h = self.height / 2.0

        # Radial distance in XZ plane
        d_radial = np.sqrt(points[:, 0] ** 2 + points[:, 2] ** 2) - self.radius

        # Axial distance
        d_axial = np.abs(points[:, 1]) - half_h

        outside = np.sqrt(np.maximum(d_radial, 0.0) ** 2 + np.maximum(d_axial, 0.0) ** 2)
        inside = np.minimum(np.maximum(d_radial, d_axial), 0.0)

        return outside + inside

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        r = self.radius
        h = self.height / 2.0
        return ((-r, -h, -r), (r, h, r))

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "cylinder",
            "radius": self.radius,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Cylinder":
        """Deserialize from dictionary."""
        return cls(
            radius=data["radius"],
            height=data["height"],
        )
