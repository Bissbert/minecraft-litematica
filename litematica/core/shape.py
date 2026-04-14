"""
Base shape abstraction using Signed Distance Functions (SDF).

Shapes are defined by their signed distance function:
- Negative values: inside the shape
- Zero: on the surface
- Positive values: outside the shape

This allows for precise voxelization and CSG operations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Iterator, ClassVar, Any, List

import numpy as np

from .types import Vec3, Vec3Int, BoundingBox


@dataclass
class ShapeParameter:
    """
    Metadata for a shape parameter - enables CLI auto-generation.

    Attributes:
        name: Parameter name (used as CLI argument)
        param_type: Python type (float, int, str)
        description: Human-readable description for help text
        default: Default value (None means required)
        min_value: Minimum allowed value (for validation)
        max_value: Maximum allowed value (for validation)
    """
    name: str
    param_type: type
    description: str
    default: Any = None
    min_value: float | None = None
    max_value: float | None = None

    @property
    def required(self) -> bool:
        """Parameter is required if no default is provided."""
        return self.default is None


class BaseShape(ABC):
    """
    Abstract base class for all shapes using signed distance functions.

    Subclasses must implement:
    - signed_distance(point): Return the SDF value at a point
    - bounding_box(): Return the axis-aligned bounding box

    The base class provides:
    - contains(point): Check if a point is inside
    - voxelize(shell_thickness): Generate block coordinates
    - signed_distance_batch(points): Evaluate SDF on (N,3) array (default: loops)
    - surface_normal(point): Approximate surface normal via central differences
    - surface_normal_batch(points): Vectorized surface normals

    Class attributes for CLI generation:
    - shape_name: Short identifier (e.g., "torus")
    - shape_description: Human-readable description
    - parameters: List of ShapeParameter for CLI arguments
    """

    # Class-level metadata for CLI generation (override in subclasses)
    shape_name: ClassVar[str] = "base"
    shape_description: ClassVar[str] = "Base shape class"
    parameters: ClassVar[List[ShapeParameter]] = []

    @abstractmethod
    def signed_distance(self, point: Vec3) -> float:
        """
        Compute the signed distance from a point to the shape surface.

        Args:
            point: (x, y, z) coordinates

        Returns:
            Negative if inside, zero on surface, positive if outside
        """
        pass

    @abstractmethod
    def bounding_box(self) -> BoundingBox:
        """
        Compute the axis-aligned bounding box containing the shape.

        Returns:
            ((min_x, min_y, min_z), (max_x, max_y, max_z))
        """
        pass

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """
        Evaluate the SDF on an (N, 3) array of points.

        Default implementation loops over signed_distance; subclasses should
        override with vectorized numpy formulas for performance.

        Args:
            points: Array of shape (N, 3) with float coordinates.

        Returns:
            Array of shape (N,) with signed distance values.
        """
        return np.array([self.signed_distance(tuple(p)) for p in points])

    def surface_normal(self, point: Vec3, eps: float = 0.5) -> Vec3:
        """
        Approximate the outward surface normal at a point via central differences.

        Uses six SDF evaluations (one per ±axis offset) and normalises the
        result.  eps should be at least 0.5 to avoid numerical noise at voxel
        boundaries.

        Args:
            point: (x, y, z) query position.
            eps: Central-difference step size (default 0.5 blocks).

        Returns:
            Unit (x, y, z) normal vector pointing outward from the surface.
        """
        x, y, z = point
        dx = self.signed_distance((x + eps, y, z)) - self.signed_distance((x - eps, y, z))
        dy = self.signed_distance((x, y + eps, z)) - self.signed_distance((x, y - eps, z))
        dz = self.signed_distance((x, y, z + eps)) - self.signed_distance((x, y, z - eps))
        length = (dx * dx + dy * dy + dz * dz) ** 0.5
        if length < 1e-9:
            length = 1.0
        return (dx / length, dy / length, dz / length)

    def surface_normal_batch(self, points: np.ndarray, eps: float = 0.5) -> np.ndarray:
        """
        Compute surface normals for an (N, 3) array of points.

        Uses signed_distance_batch with six axis-offset evaluations to compute
        central-difference gradients, then normalises each row.

        Args:
            points: Array of shape (N, 3).
            eps: Central-difference step size (default 0.5 blocks).

        Returns:
            Array of shape (N, 3) with unit normal vectors.
        """
        e = eps
        ex = np.array([e, 0.0, 0.0])
        ey = np.array([0.0, e, 0.0])
        ez = np.array([0.0, 0.0, e])

        grad_x = self.signed_distance_batch(points + ex) - self.signed_distance_batch(points - ex)
        grad_y = self.signed_distance_batch(points + ey) - self.signed_distance_batch(points - ey)
        grad_z = self.signed_distance_batch(points + ez) - self.signed_distance_batch(points - ez)

        # Stack into (N, 3)
        gradient = np.stack([grad_x, grad_y, grad_z], axis=1)

        # Normalise row-wise; clamp length to avoid divide-by-zero
        length = np.linalg.norm(gradient, axis=1, keepdims=True)
        length = np.where(length > 1e-9, length, 1.0)
        return gradient / length

    def contains(self, point: Vec3) -> bool:
        """
        Check if a point is inside or on the surface of the shape.

        Args:
            point: (x, y, z) coordinates

        Returns:
            True if inside or on surface (SDF <= 0)
        """
        return self.signed_distance(point) <= 0

    def voxelize(self, shell_thickness: float = 0.0) -> Iterator[Vec3Int]:
        """
        Generate integer block coordinates for this shape using numpy vectorization.

        Builds a meshgrid over the (padded) bounding box, evaluates
        signed_distance_batch once, then masks by the shell/solid threshold.

        Args:
            shell_thickness: If > 0, generate only a hollow shell of this
                           thickness (in blocks). If 0, generate solid shape.

        Yields:
            (x, y, z) integer coordinates of blocks
        """
        (min_pt, max_pt) = self.bounding_box()

        # Pad the bounding box to ensure we don't miss edge blocks
        pad = 2
        min_x = int(min_pt[0]) - pad
        min_y = int(min_pt[1]) - pad
        min_z = int(min_pt[2]) - pad
        max_x = int(max_pt[0]) + pad + 1
        max_y = int(max_pt[1]) + pad + 1
        max_z = int(max_pt[2]) + pad + 1

        # Build coordinate arrays using numpy
        xs = np.arange(min_x, max_x, dtype=np.float64)
        ys = np.arange(min_y, max_y, dtype=np.float64)
        zs = np.arange(min_z, max_z, dtype=np.float64)

        # Meshgrid: shape (nx, ny, nz) for each axis
        gx, gy, gz = np.meshgrid(xs, ys, zs, indexing='ij')

        # Flatten to (N, 3) point array
        points = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1)

        # Evaluate SDF in one batch call
        dists = self.signed_distance_batch(points)

        # Apply shell/solid mask (same semantics as the original scalar loop)
        if shell_thickness > 0:
            half_shell = shell_thickness / 2.0
            fudge = 0.3
            mask = np.abs(dists) <= half_shell + fudge
        else:
            # Solid mode: include everything inside (fudge = 0.5)
            mask = dists <= 0.5

        # Yield surviving integer positions
        surviving = points[mask].astype(np.int64)
        for row in surviving:
            yield (int(row[0]), int(row[1]), int(row[2]))

    def get_blocks(self, shell_thickness: float = 2.0) -> List[Vec3Int]:
        """
        Convenience method to get all block coordinates as a list.

        Args:
            shell_thickness: Shell thickness (0 for solid)

        Returns:
            List of (x, y, z) integer coordinates
        """
        return list(self.voxelize(shell_thickness))
