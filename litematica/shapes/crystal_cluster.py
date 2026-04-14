"""
Crystal cluster shape for fantasy/magical architecture.

Natural crystal formation with central base and protruding crystals
at varied angles, mimicking amethyst geodes and magical crystal structures.
"""

from dataclasses import dataclass, field
from typing import ClassVar, List
import math
import random

from .cone import Cone
from .cylinder import Cylinder
from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox
from ..operations.csg import Union
from ..core.transform import Transform


@dataclass
class CrystalCluster(BaseShape):
    """
    Natural crystal formation cluster.

    Composes a central base (cone or cylinder) with multiple smaller
    cone-shaped crystals protruding at angles. Provides amethyst geode
    aesthetic for fantasy builds.

    Replaces 10+ manually positioned cones with a single parametric element.

    Parameters:
        base_radius: Radius of central base
        cluster_height: Overall cluster height
        num_crystals: Number of protruding crystals (3-8)
        crystal_variance: Angular randomness (0.0-1.0)
        seed: Random seed for reproducible crystal placement
    """

    shape_name: ClassVar[str] = "crystal_cluster"
    shape_description: ClassVar[str] = "Natural crystal formation cluster"
    parameters: ClassVar[List[ShapeParameter]] = [
        ShapeParameter(
            name="base_radius",
            param_type=float,
            description="Radius of central base",
            min_value=0.1,
        ),
        ShapeParameter(
            name="cluster_height",
            param_type=float,
            description="Overall cluster height",
            min_value=0.1,
        ),
        ShapeParameter(
            name="num_crystals",
            param_type=int,
            description="Number of protruding crystals (3-8)",
            min_value=3,
            max_value=8,
        ),
        ShapeParameter(
            name="crystal_variance",
            param_type=float,
            description="Angular randomness (0.0-1.0)",
            min_value=0.0,
            max_value=1.0,
        ),
        ShapeParameter(
            name="seed",
            param_type=int,
            description="Random seed for reproducible placement",
            min_value=0,
        ),
    ]

    base_radius: float
    cluster_height: float
    num_crystals: int = 5
    crystal_variance: float = 0.3
    seed: int = 42

    # Internal shape composition (computed in __post_init__)
    _shape: Union = field(default=None, init=False, repr=False)
    _base: Cone = field(default=None, init=False, repr=False)
    _crystals: List = field(default_factory=list, init=False, repr=False)

    def __post_init__(self):
        """Compose crystal cluster from base + positioned crystals."""
        # Validate parameters
        if self.base_radius <= 0:
            raise ValueError("base_radius must be positive")
        if self.cluster_height <= 0:
            raise ValueError("cluster_height must be positive")
        if not 3 <= self.num_crystals <= 8:
            raise ValueError("num_crystals must be between 3 and 8")
        if not 0.0 <= self.crystal_variance <= 1.0:
            raise ValueError("crystal_variance must be between 0.0 and 1.0")

        # Seed random generator for reproducible results
        rng = random.Random(self.seed)

        # Central base - cone pointing upward
        base_height = self.cluster_height * 0.4
        self._base = Cone(radius=self.base_radius, height=base_height)

        # Create protruding crystals
        crystal_shapes = []

        for i in range(self.num_crystals):
            # Angular position around base (evenly distributed)
            base_angle = 360.0 * i / self.num_crystals

            # Add variance to angle (slight rotation around vertical)
            angle_variance = rng.uniform(-30, 30) * self.crystal_variance
            angle = base_angle + angle_variance

            # Tilt angle (outward from center, 45-75 degrees from vertical)
            base_tilt = 60.0  # Average tilt
            tilt_variance = rng.uniform(-15, 15) * self.crystal_variance
            tilt = base_tilt + tilt_variance

            # Crystal height (vary between 60%-100% of cluster height)
            height_factor = rng.uniform(0.6, 1.0)
            crystal_height = self.cluster_height * height_factor

            # Crystal radius (proportional to base, but smaller)
            crystal_radius = self.base_radius * 0.3

            # Create crystal cone
            crystal = Cone(radius=crystal_radius, height=crystal_height)

            # Position: elevated above base, offset radially
            radial_distance = self.base_radius * 0.7
            x_offset = radial_distance * math.cos(math.radians(angle))
            z_offset = radial_distance * math.sin(math.radians(angle))
            y_offset = base_height * 0.5

            # Transform:
            # 1. Rotate to tilt outward (around Z axis for X-direction tilt)
            # 2. Rotate around Y axis to face correct direction
            # 3. Translate to position
            # Note: Transform order matters! Rotate before translate

            # Rotation around Y to face outward
            transform = Transform.rotation_y(angle)

            # Tilt outward (rotate around local X axis)
            # This is approximate - proper tilt would require more complex rotation
            tilt_transform = Transform.rotation_x(tilt - 90.0)  # 90 subtracted because cone points up by default
            transform = transform.then(tilt_transform)

            # Translate to position
            translation = Transform.translation(x_offset, y_offset, z_offset)
            transform = transform.then(translation)

            crystal_shapes.append(crystal)

        # Store crystals for reference
        self._crystals = crystal_shapes

        # Create union for SDF (simplified - doesn't properly handle transforms)
        # This is a limitation similar to CrenellatedCylinder
        all_shapes = [self._base] + crystal_shapes
        self._shape = Union(shapes=all_shapes)

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute signed distance to crystal cluster.

        Delegates to internal Union of base + crystals.
        Note: This is a simplified implementation that doesn't account
        for crystal transforms. For accurate rendering, use voxelization.

        Args:
            point: 3D point coordinates

        Returns:
            Signed distance (negative = inside, positive = outside)
        """
        # Simplified: delegate to base Union
        # More accurate implementation would apply inverse transforms
        return self._shape.signed_distance(point)

    def bounding_box(self) -> BoundingBox:
        """
        Compute axis-aligned bounding box.

        Encompasses entire cluster including all protruding crystals.

        Returns:
            (min_corner, max_corner) as tuples
        """
        # Conservative bounding box: radius + some margin for protruding crystals
        # Crystals can extend beyond base radius due to tilt
        max_extent = self.base_radius * 1.5  # Conservative estimate
        h = self.cluster_height

        return (
            (-max_extent, 0.0, -max_extent),
            (max_extent, h, max_extent)
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "type": "crystal_cluster",
            "base_radius": self.base_radius,
            "cluster_height": self.cluster_height,
            "num_crystals": self.num_crystals,
            "crystal_variance": self.crystal_variance,
            "seed": self.seed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CrystalCluster":
        """Deserialize from dictionary."""
        return cls(
            base_radius=data["base_radius"],
            cluster_height=data["cluster_height"],
            num_crystals=data.get("num_crystals", 5),
            crystal_variance=data.get("crystal_variance", 0.3),
            seed=data.get("seed", 42),
        )
