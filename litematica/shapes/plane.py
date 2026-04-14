"""
Plane shape implementation.

An infinite 2D plane for CSG cutting operations.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Plane(BaseShape):
    """
    An infinite 2D plane defined by a normal vector and distance from origin.

    The plane divides 3D space into two half-spaces. Points are "inside" (negative SDF)
    on one side and "outside" (positive SDF) on the other.

    Primarily used for CSG cutting operations:
    - Intersection(shape, plane) cuts the shape along the plane
    - Difference(shape, plane) removes one side of the shape

    Parameters:
        normal_x: X component of plane normal vector
        normal_y: Y component of plane normal vector
        normal_z: Z component of plane normal vector
        distance: Signed distance from origin along the normal
    """

    shape_name: ClassVar[str] = "plane"
    shape_description: ClassVar[str] = "Infinite 2D plane for CSG operations"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="normal_x",
            param_type=float,
            description="X component of plane normal",
            default=0.0,
        ),
        ShapeParameter(
            name="normal_y",
            param_type=float,
            description="Y component of plane normal",
            default=1.0,
        ),
        ShapeParameter(
            name="normal_z",
            param_type=float,
            description="Z component of plane normal",
            default=0.0,
        ),
        ShapeParameter(
            name="distance",
            param_type=float,
            description="Distance from origin along normal",
            default=0.0,
        ),
    ]

    normal_x: float
    normal_y: float
    normal_z: float
    distance: float

    def __post_init__(self):
        """Validate and normalize the normal vector."""
        # Compute length of normal
        length = math.sqrt(
            self.normal_x ** 2 + self.normal_y ** 2 + self.normal_z ** 2
        )

        if length < 1e-10:
            raise ValueError(
                "normal vector must be non-zero (cannot define plane with zero normal)"
            )

        # Normalize the normal vector for consistent SDF computation
        self.normal_x /= length
        self.normal_y /= length
        self.normal_z /= length

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to plane.

        The distance is positive on the side the normal points to,
        and negative on the opposite side.

        Args:
            point: (x, y, z) coordinates

        Returns:
            Signed distance: positive if on normal side, negative on opposite side
        """
        x, y, z = point

        # Plane equation: nx*x + ny*y + nz*z = distance
        # Signed distance: nx*x + ny*y + nz*z - distance
        return (
            self.normal_x * x + self.normal_y * y + self.normal_z * z - self.distance
        )

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized plane SDF: dot(n, p) - d."""
        normal = np.array([self.normal_x, self.normal_y, self.normal_z])
        return points @ normal - self.distance

    def bounding_box(self) -> BoundingBox:
        """
        Compute bounding box for plane.

        Since a plane is infinite, we return a very large bounding box.
        In practice, when used in CSG operations, the actual bounds will
        come from the other shape being cut.
        """
        # Return a large but finite bounding box
        large = 1000.0
        return ((-large, -large, -large), (large, large, large))

    @classmethod
    def horizontal(cls, y: float) -> "Plane":
        """
        Create a horizontal plane at height y.

        Args:
            y: Height of the plane

        Returns:
            Plane with normal pointing up (0, 1, 0) at height y
        """
        return cls(normal_x=0.0, normal_y=1.0, normal_z=0.0, distance=y)

    @classmethod
    def vertical_x(cls, x: float) -> "Plane":
        """
        Create a vertical plane perpendicular to X axis at position x.

        Args:
            x: Position along X axis

        Returns:
            Plane with normal pointing along +X (1, 0, 0) at position x
        """
        return cls(normal_x=1.0, normal_y=0.0, normal_z=0.0, distance=x)

    @classmethod
    def vertical_z(cls, z: float) -> "Plane":
        """
        Create a vertical plane perpendicular to Z axis at position z.

        Args:
            z: Position along Z axis

        Returns:
            Plane with normal pointing along +Z (0, 0, 1) at position z
        """
        return cls(normal_x=0.0, normal_y=0.0, normal_z=1.0, distance=z)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "plane",
            "normal_x": self.normal_x,
            "normal_y": self.normal_y,
            "normal_z": self.normal_z,
            "distance": self.distance,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Plane":
        """Deserialize from dictionary."""
        return cls(
            normal_x=data["normal_x"],
            normal_y=data["normal_y"],
            normal_z=data["normal_z"],
            distance=data["distance"],
        )
