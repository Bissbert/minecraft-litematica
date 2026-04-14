"""
Cone shape implementation.

A cone is defined by radius (at base) and height, with tip pointing upward along Y axis.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Cone(BaseShape):
    """
    A cone with base at bottom and tip at top, oriented along the Y axis, centered at origin.

    Parameters:
        radius: Radius of the cone at its base
        height: Height of the cone (extends from -height/2 to +height/2, tip at top)
    """

    shape_name: ClassVar[str] = "cone"
    shape_description: ClassVar[str] = "Cone along Y axis with base radius and height"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of the cone at the base",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Height of the cone",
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
        Compute signed distance to finite cone surface.

        The cone has its base at y = -height/2 and tip at y = +height/2.
        The radius tapers linearly from 'radius' at the base to 0 at the tip.
        """
        x, y, z = point
        half_h = self.height / 2.0

        # Radius at this height (linear taper from base to tip)
        # At y = -half_h (base): factor = 0, r_at_y = radius
        # At y = +half_h (tip): factor = 1, r_at_y = 0
        taper_factor = (y + half_h) / self.height
        taper_factor = max(0.0, min(1.0, taper_factor))  # Clamp to [0, 1]
        r_at_y = self.radius * (1.0 - taper_factor)

        # Distance to infinite cone surface (in XZ plane)
        d_radial = math.sqrt(x * x + z * z) - r_at_y

        # Distance to caps (along Y axis)
        d_axial = abs(y) - half_h

        # Combine for finite cone SDF
        # Outside: use distance to nearest edge
        outside = math.sqrt(max(d_radial, 0) ** 2 + max(d_axial, 0) ** 2)
        # Inside: negative of distance to nearest surface
        inside = min(max(d_radial, d_axial), 0)

        return outside + inside

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized finite cone SDF (Y-axis aligned, linear taper)."""
        half_h = self.height / 2.0

        # Taper factor per point (clamped to [0, 1])
        taper = np.clip((points[:, 1] + half_h) / self.height, 0.0, 1.0)
        r_at_y = self.radius * (1.0 - taper)

        d_radial = np.sqrt(points[:, 0] ** 2 + points[:, 2] ** 2) - r_at_y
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
            "type": "cone",
            "radius": self.radius,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Cone":
        """Deserialize from dictionary."""
        return cls(
            radius=data["radius"],
            height=data["height"],
        )
