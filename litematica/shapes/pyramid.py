"""
Pyramid shape implementation.

A pyramid is defined by base dimensions and height, with a rectangular base
tapering to a point at the top.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Pyramid(BaseShape):
    """
    A pyramid with rectangular base at bottom and tip at top, centered at origin.

    The pyramid has a rectangular base and four triangular faces that meet at a point.

    Parameters:
        base_width: Width of the base (X dimension)
        base_depth: Depth of the base (Z dimension)
        height: Height of the pyramid (extends from -height/2 to +height/2, tip at top)
    """

    shape_name: ClassVar[str] = "pyramid"
    shape_description: ClassVar[str] = "Pyramid with rectangular base and height"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="base_width",
            param_type=float,
            description="Width of the base along X axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="base_depth",
            param_type=float,
            description="Depth of the base along Z axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Height of the pyramid",
            min_value=0.1,
        ),
    ]

    base_width: float
    base_depth: float
    height: float

    def __post_init__(self):
        """Validate parameters."""
        if self.base_width <= 0:
            raise ValueError("base_width must be positive")
        if self.base_depth <= 0:
            raise ValueError("base_depth must be positive")
        if self.height <= 0:
            raise ValueError("height must be positive")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to pyramid surface.

        The pyramid has its base at y = -height/2 and tip at y = +height/2.
        The cross-section tapers linearly from base dimensions to zero at the tip.
        """
        x, y, z = point
        half_h = self.height / 2.0

        # Taper factor: 0 at base, 1 at tip
        taper_factor = (y + half_h) / self.height
        taper_factor = max(0.0, min(1.0, taper_factor))  # Clamp to [0, 1]

        # Half-extents at this height (linear taper to point)
        hx = (self.base_width / 2.0) * (1.0 - taper_factor)
        hz = (self.base_depth / 2.0) * (1.0 - taper_factor)

        # Distance to each face in the horizontal plane
        dx = abs(x) - hx
        dz = abs(z) - hz

        # Distance to caps (along Y axis)
        dy = abs(y) - half_h

        # Combine for pyramid SDF (similar to box SDF)
        # Outside distance (to corner/edge/face)
        outside = math.sqrt(
            max(dx, 0) ** 2 + max(dy, 0) ** 2 + max(dz, 0) ** 2
        )

        # Inside distance (negative, to nearest surface)
        inside = min(max(dx, dy, dz), 0)

        return outside + inside

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized pyramid SDF with linear taper."""
        half_h = self.height / 2.0

        taper = np.clip((points[:, 1] + half_h) / self.height, 0.0, 1.0)

        hx = (self.base_width / 2.0) * (1.0 - taper)
        hz = (self.base_depth / 2.0) * (1.0 - taper)

        dx = np.abs(points[:, 0]) - hx
        dz = np.abs(points[:, 2]) - hz
        dy = np.abs(points[:, 1]) - half_h

        outside = np.sqrt(
            np.maximum(dx, 0.0) ** 2 + np.maximum(dy, 0.0) ** 2 + np.maximum(dz, 0.0) ** 2
        )
        inside = np.minimum(np.maximum(np.maximum(dx, dy), dz), 0.0)

        return outside + inside

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        hw = self.base_width / 2.0
        hh = self.height / 2.0
        hd = self.base_depth / 2.0
        return ((-hw, -hh, -hd), (hw, hh, hd))

    @classmethod
    def square_pyramid(cls, base_size: float, height: float) -> "Pyramid":
        """Create a pyramid with square base."""
        return cls(base_width=base_size, base_depth=base_size, height=height)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "pyramid",
            "base_width": self.base_width,
            "base_depth": self.base_depth,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Pyramid":
        """Deserialize from dictionary."""
        return cls(
            base_width=data["base_width"],
            base_depth=data["base_depth"],
            height=data["height"],
        )
