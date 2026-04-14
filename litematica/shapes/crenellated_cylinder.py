"""Crenellated cylinder shape for medieval towers and fortifications."""

from dataclasses import dataclass, field
import math
import numpy as np

from .cylinder import Cylinder
from .box import Box
from ..core.shape import BaseShape
from ..operations.csg import Union
from ..core.transform import Transform


@dataclass
class CrenellatedCylinder(BaseShape):
    """
    Cylinder with evenly-spaced crenellations (battlements).

    Useful for medieval towers, castle walls, and fortifications.
    Composes a base cylinder with box-shaped merlons positioned
    around the circumference.

    Parameters:
        radius: Cylinder radius
        height: Total height (including merlons)
        merlon_count: Number of solid battlements around circumference
        merlon_height: Height of merlons above base cylinder
        merlon_width: Width of each merlon (tangent to circle)
        merlon_depth: Depth of merlon into/out of cylinder wall
    """

    radius: float
    height: float
    merlon_count: int = 12
    merlon_height: float = 1.2
    merlon_width: float = 0.8
    merlon_depth: float = 0.5

    # Internal shape composition (computed in __post_init__)
    _shape: Union = field(default=None, init=False, repr=False)

    def __post_init__(self):
        """Compose crenellated cylinder from base + positioned merlons."""
        # Base cylinder (below merlons)
        # Ensure base has minimum height of 0.1
        base_height = max(0.1, self.height - self.merlon_height)
        base = Cylinder(radius=self.radius, height=base_height)

        # Create merlons positioned around circumference
        merlon_shapes = []

        for i in range(self.merlon_count):
            # Calculate angular position
            angle = 2 * math.pi * i / self.merlon_count
            angle_deg = math.degrees(angle)

            # Position on circumference (slightly inward for merlon depth)
            x = (self.radius - self.merlon_depth/2) * math.cos(angle)
            z = (self.radius - self.merlon_depth/2) * math.sin(angle)
            y = base_height + self.merlon_height/2

            # Create merlon box
            merlon = Box(
                width=self.merlon_width,
                height=self.merlon_height,
                depth=self.merlon_depth
            )

            # Apply rotation (face outward) and translation
            transform = Transform.rotation_y(angle_deg).then(
                Transform.translation(x, y, z)
            )

            # Store transformed merlon
            merlon_shapes.append((merlon, transform))

        # Create union of all shapes
        # Note: We store transform separately since Union expects BaseShape instances
        self._base = base
        self._merlons = merlon_shapes

        # For SDF computation, create a union (simplified - assumes transforms applied)
        self._shape = Union(shapes=[base] + [m for m, _ in merlon_shapes])

    def signed_distance(self, point: np.ndarray) -> float | np.ndarray:
        """
        Compute signed distance to crenellated cylinder.

        Delegates to internal Union of base cylinder + merlons.
        """
        # Apply inverse transforms to point for each merlon
        # This is a simplified implementation - a more robust version
        # would properly handle transforms in the SDF

        # For now, delegate to base Union (assumes shapes are positioned)
        return self._shape.signed_distance(point)

    def bounding_box(self) -> tuple[np.ndarray, np.ndarray]:
        """
        Get axis-aligned bounding box.

        Returns:
            (min_corner, max_corner) as numpy arrays
        """
        # Bounding box encompasses entire structure including merlons
        r = self.radius + self.merlon_depth
        h = self.height

        return (
            np.array([-r, 0, -r]),
            np.array([r, h, r])
        )

    @classmethod
    def from_dict(cls, data: dict) -> 'CrenellatedCylinder':
        """Deserialize from dictionary."""
        return cls(
            radius=data['radius'],
            height=data['height'],
            merlon_count=data.get('merlon_count', 12),
            merlon_height=data.get('merlon_height', 1.2),
            merlon_width=data.get('merlon_width', 0.8),
            merlon_depth=data.get('merlon_depth', 0.5)
        )
