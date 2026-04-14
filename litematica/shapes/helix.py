"""
Helix (spiral) shape implementation.

A helix is a parametric curve that spirals around an axis.
This implementation creates a volumetric helix with thickness.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class Helix(BaseShape):
    """
    A helix spiral shape centered at origin, spiraling around the Y axis.

    The helix is defined by a parametric curve that spirals upward.
    Thickness is added to create a volumetric tube along the curve.

    Parameters:
        radius: Radius of the helix path (distance from Y axis)
        height: Total height of the helix
        turns: Number of complete 360° rotations
        thickness: Thickness of the helix tube
    """

    shape_name: ClassVar[str] = "helix"
    shape_description: ClassVar[str] = "Spiral helix shape around Y axis"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="radius",
            param_type=float,
            description="Radius of the helix path",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Total height of the helix",
            min_value=0.1,
        ),
        ShapeParameter(
            name="turns",
            param_type=float,
            description="Number of complete rotations",
            min_value=0.1,
        ),
        ShapeParameter(
            name="thickness",
            param_type=float,
            description="Thickness of the helix tube",
            min_value=0.1,
        ),
    ]

    radius: float
    height: float
    turns: float
    thickness: float

    def __post_init__(self):
        """Validate parameters."""
        if self.radius <= 0:
            raise ValueError("radius must be positive")
        if self.height <= 0:
            raise ValueError("height must be positive")
        if self.turns <= 0:
            raise ValueError("turns must be positive")
        if self.thickness <= 0:
            raise ValueError("thickness must be positive")

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute approximate signed distance to helix surface.

        Uses Newton-Raphson iteration to find the closest point on the helix curve,
        then subtracts the thickness. This is an approximation, not a perfect SDF.

        Args:
            point: (x, y, z) coordinates

        Returns:
            Approximate signed distance to helix surface
        """
        x, y, z = point

        # Early rejection for points far outside the bounding cylinder
        radial_dist = math.sqrt(x * x + z * z)
        if y < -self.thickness or y > self.height + self.thickness:
            # Outside the height range
            dy = max(0, max(-y, y - self.height))
            dr = max(0, radial_dist - (self.radius + self.thickness))
            return math.sqrt(dy * dy + dr * dr)

        # Initial guess: project y to parameter t
        t = max(0.0, min(1.0, y / self.height)) if self.height > 0 else 0.5

        # Newton-Raphson iteration to find closest point on helix curve
        iterations = 5
        for _ in range(iterations):
            angle = 2 * math.pi * self.turns * t
            c, s = math.cos(angle), math.sin(angle)

            # Helix point at parameter t
            hx = self.radius * c
            hy = self.height * t
            hz = self.radius * s

            # Derivative of helix with respect to t
            omega = 2 * math.pi * self.turns
            dhx_dt = -self.radius * omega * s
            dhy_dt = self.height
            dhz_dt = self.radius * omega * c

            # Vector from helix point to query point
            dx = x - hx
            dy = y - hy
            dz = z - hz

            # Dot product: how aligned the vector is with the helix tangent
            dot = dx * dhx_dt + dy * dhy_dt + dz * dhz_dt

            # Magnitude squared of the derivative
            deriv_len_sq = dhx_dt ** 2 + dhy_dt ** 2 + dhz_dt ** 2

            if deriv_len_sq > 1e-10:
                # Update t using Newton's method
                t = t + dot / deriv_len_sq
                t = max(0.0, min(1.0, t))  # Clamp to [0, 1]

        # Compute final distance to helix curve at optimized t
        angle = 2 * math.pi * self.turns * t
        hx = self.radius * math.cos(angle)
        hy = self.height * t
        hz = self.radius * math.sin(angle)

        dx = x - hx
        dy = y - hy
        dz = z - hz

        dist_to_curve = math.sqrt(dx * dx + dy * dy + dz * dz)

        # Subtract thickness to get signed distance to surface
        return dist_to_curve - self.thickness

    def bounding_box(self) -> BoundingBox:
        """Compute axis-aligned bounding box."""
        r = self.radius + self.thickness
        h = self.height
        return ((-r, 0, -r), (r, h, r))

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "helix",
            "radius": self.radius,
            "height": self.height,
            "turns": self.turns,
            "thickness": self.thickness,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Helix":
        """Deserialize from dictionary."""
        return cls(
            radius=data["radius"],
            height=data["height"],
            turns=data["turns"],
            thickness=data["thickness"],
        )
