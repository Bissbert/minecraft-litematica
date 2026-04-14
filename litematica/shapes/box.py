"""
Box (cuboid) shape implementation.

A box is defined by width, height, and depth dimensions.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Box(BaseShape):
    """
    An axis-aligned box (cuboid) centered at the origin.

    Parameters:
        width: Size along X axis
        height: Size along Y axis
        depth: Size along Z axis
    """

    shape_name: ClassVar[str] = "box"
    shape_description: ClassVar[str] = "Axis-aligned box with width, height, and depth"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="width",
            param_type=float,
            description="Size along X axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Size along Y axis",
            min_value=0.1,
        ),
        ShapeParameter(
            name="depth",
            param_type=float,
            description="Size along Z axis",
            min_value=0.1,
        ),
    ]

    width: float
    height: float
    depth: float

    def __post_init__(self):
        """Validate parameters."""
        if self.width <= 0:
            raise ValueError("width must be positive")
        if self.height <= 0:
            raise ValueError("height must be positive")
        if self.depth <= 0:
            raise ValueError("depth must be positive")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to box surface.

        The box SDF uses the distance to the nearest face/edge/corner.
        """
        x, y, z = point

        # Half-extents
        hx = self.width / 2.0
        hy = self.height / 2.0
        hz = self.depth / 2.0

        # Distance to each face (negative if inside)
        dx = abs(x) - hx
        dy = abs(y) - hy
        dz = abs(z) - hz

        # Outside distance (to corner/edge/face)
        outside = math.sqrt(
            max(dx, 0) ** 2 + max(dy, 0) ** 2 + max(dz, 0) ** 2
        )

        # Inside distance (negative, to nearest face)
        inside = min(max(dx, dy, dz), 0)

        return outside + inside

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized box SDF."""
        hx = self.width / 2.0
        hy = self.height / 2.0
        hz = self.depth / 2.0

        half = np.array([hx, hy, hz])
        # q: per-axis distance beyond the half-extent (positive = outside)
        q = np.abs(points) - half

        # outside: distance to the nearest corner/edge/face from outside
        outside = np.linalg.norm(np.maximum(q, 0.0), axis=1)

        # inside: negative distance to nearest face (only when fully inside)
        inside = np.minimum(np.max(q, axis=1), 0.0)

        return outside + inside

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        hx = self.width / 2.0
        hy = self.height / 2.0
        hz = self.depth / 2.0
        return ((-hx, -hy, -hz), (hx, hy, hz))

    @classmethod
    def cube(cls, size: float) -> "Box":
        """Create a cube with equal dimensions."""
        return cls(width=size, height=size, depth=size)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "box",
            "width": self.width,
            "height": self.height,
            "depth": self.depth,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Box":
        """Deserialize from dictionary."""
        return cls(
            width=data["width"],
            height=data["height"],
            depth=data["depth"],
        )
