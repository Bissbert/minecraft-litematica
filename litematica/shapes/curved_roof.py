"""
Curved roof shape for East Asian architecture.

Implements traditional concave roof profiles with upturned corners,
characteristic of Chinese, Japanese, Korean, Thai, and Vietnamese architecture.
"""

from dataclasses import dataclass
from typing import ClassVar, List
import math

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox


@dataclass
class CurvedRoof(BaseShape):
    """
    East Asian curved roof with concave profile and upturned corners.

    Features a concave curve from ridge to eaves (catenary-like profile)
    and upturned corners characteristic of traditional Asian architecture.
    This single shape replaces Pyramid for authentic cultural representation.

    Parameters:
        base_width: Width at base (X dimension)
        base_depth: Depth at base (Z dimension)
        height: Peak height at ridge
        curvature: Concave curve intensity (0.0 = linear/Pyramid, 1.0 = maximum curve)
        corner_upturn: Corner upturn angle in degrees (0-30)
    """

    shape_name: ClassVar[str] = "curved_roof"
    shape_description: ClassVar[str] = "East Asian curved roof with concave profile"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="base_width",
            param_type=float,
            description="Width at base (X dimension)",
            min_value=0.1,
        ),
        ShapeParameter(
            name="base_depth",
            param_type=float,
            description="Depth at base (Z dimension)",
            min_value=0.1,
        ),
        ShapeParameter(
            name="height",
            param_type=float,
            description="Peak height at ridge",
            min_value=0.1,
        ),
        ShapeParameter(
            name="curvature",
            param_type=float,
            description="Concave curve intensity (0.0-1.0)",
            min_value=0.0,
            max_value=1.0,
        ),
        ShapeParameter(
            name="corner_upturn",
            param_type=float,
            description="Corner upturn angle in degrees (0-30)",
            min_value=0.0,
            max_value=30.0,
        ),
    ]

    base_width: float
    base_depth: float
    height: float
    curvature: float = 0.5
    corner_upturn: float = 15.0

    def __post_init__(self):
        """Validate parameters."""
        if self.base_width <= 0:
            raise ValueError("base_width must be positive")
        if self.base_depth <= 0:
            raise ValueError("base_depth must be positive")
        if self.height <= 0:
            raise ValueError("height must be positive")
        if not 0.0 <= self.curvature <= 1.0:
            raise ValueError("curvature must be between 0.0 and 1.0")
        if not 0.0 <= self.corner_upturn <= 30.0:
            raise ValueError("corner_upturn must be between 0.0 and 30.0 degrees")

    def _compute_effective_height(self, x: float, z: float) -> float:
        """
        Compute position-dependent effective height.

        Combines:
        1. Concave curve (ridge to eaves)
        2. Corner upturn (elevated corners)

        Args:
            x: X coordinate
            z: Z coordinate

        Returns:
            Effective height at this XZ position
        """
        half_w = self.base_width / 2.0
        half_d = self.base_depth / 2.0

        # Distance from center in XZ plane
        # Weighted by dimensions to handle rectangular roofs
        dist_x = abs(x) / half_w if half_w > 1e-10 else 0.0
        dist_z = abs(z) / half_d if half_d > 1e-10 else 0.0

        # Maximum normalized distance (Chebyshev distance for rectangular pyramid shape)
        t = max(dist_x, dist_z)
        t = min(1.0, t)  # Clamp to [0, 1]

        # Concave curve factor using cosine (catenary approximation)
        # t = 0 (ridge/center) → curve_factor = 1.0 (full height)
        # t = 1 (edge) → curve_factor depends on curvature parameter
        # curvature = 0.0 → linear (like pyramid)
        # curvature = 1.0 → strong concave dip in middle
        curve_factor = 1.0 - self.curvature * (math.cos(t * math.pi) + 1.0) / 2.0

        # Corner upturn factor
        # corners (where both dist_x and dist_z are high) get extra height
        corner_factor = dist_x * dist_z  # 1.0 at corners, 0.0 on edges/center
        upturn_radians = math.radians(self.corner_upturn)
        upturn_height = corner_factor * math.tan(upturn_radians) * self.height * 0.3

        # Combine: base height modified by curve + corner upturn
        effective_height = self.height * curve_factor + upturn_height

        return effective_height

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to curved roof surface.

        Uses a pyramid-like SDF but with position-dependent height
        that varies based on curvature and corner upturn parameters.

        Args:
            point: 3D point coordinates

        Returns:
            Signed distance (negative = inside, positive = outside)
        """
        x, y, z = point

        half_w = self.base_width / 2.0
        half_d = self.base_depth / 2.0

        # Get effective height at this XZ position
        effective_height = self._compute_effective_height(x, z)

        # Compute taper factor based on Y position
        # At y = 0 (base), taper = 0 (full width/depth)
        # At y = effective_height (top), taper = 1 (point)
        if effective_height > 1e-10:
            taper_factor = y / effective_height
            taper_factor = max(0.0, min(1.0, taper_factor))
        else:
            taper_factor = 1.0

        # Current half-dimensions at this height
        hx = half_w * (1.0 - taper_factor)
        hz = half_d * (1.0 - taper_factor)

        # Distance to edges in each dimension
        dx = abs(x) - hx
        dz = abs(z) - hz
        dy = abs(y) - effective_height / 2.0

        # Pyramid SDF formula
        # Outside: Euclidean distance to nearest surface
        outside = math.sqrt(max(dx, 0.0)**2 + max(dy, 0.0)**2 + max(dz, 0.0)**2)

        # Inside: maximum of signed distances (most constraining)
        inside = min(max(dx, dy, dz), 0.0)

        return outside + inside

    def bounding_box(self) -> BoundingBox:
        """
        Compute axis-aligned bounding box.

        Accounts for maximum height including corner upturns.

        Returns:
            (min_corner, max_corner) as tuples
        """
        half_w = self.base_width / 2.0
        half_d = self.base_depth / 2.0

        # Maximum height at corners (base height + maximum possible upturn)
        upturn_radians = math.radians(self.corner_upturn)
        max_upturn = math.tan(upturn_radians) * self.height * 0.3
        max_height = self.height + max_upturn

        return (
            (-half_w, 0.0, -half_d),
            (half_w, max_height, half_d)
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "curved_roof",
            "base_width": self.base_width,
            "base_depth": self.base_depth,
            "height": self.height,
            "curvature": self.curvature,
            "corner_upturn": self.corner_upturn,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CurvedRoof":
        """Deserialize from dictionary."""
        return cls(
            base_width=data["base_width"],
            base_depth=data["base_depth"],
            height=data["height"],
            curvature=data.get("curvature", 0.5),
            corner_upturn=data.get("corner_upturn", 15.0),
        )
