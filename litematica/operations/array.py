"""
Array, Mirror, and Pattern operators for repeating shapes.

All operators are BaseShape subclasses using SDF composition (minimum of
all replica SDFs, equivalent to CSG Union semantics without materialising
intermediate shapes).

LinearArray
-----------
Repeats a child shape ``count`` times along an offset vector.

RadialArray
-----------
Repeats a child shape ``count`` times evenly around an axis through a center
point.  Each replica is the child evaluated after rotating the query point
by ``-i * (2π / count)`` around the axis.

Mirror
------
Mirrors a child shape across the X, Y, or Z plane through the origin.
SDF = min(child(p), child(reflect(p))).

GridPattern
-----------
2-D grid of copies in the XZ plane, implemented via two nested LinearArrays.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import ClassVar, List, Tuple

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, Vec3Int, BoundingBox


# ---------------------------------------------------------------------------
# LinearArray
# ---------------------------------------------------------------------------

@dataclass
class LinearArray(BaseShape):
    """
    Repeat a child shape along an offset vector.

    Copies are placed at positions ``i * offset`` for ``i`` in
    ``range(count)``, so the first copy is at the origin (overlapping the
    child as-is).

    SDF = min over all i of child.signed_distance(p - i * offset).

    Args:
        child:  The shape to repeat.
        count:  Number of copies (>= 1).
        offset: Translation applied between successive copies, as (dx, dy, dz).
    """

    shape_name: ClassVar[str] = "linear_array"
    shape_description: ClassVar[str] = "Repeat a shape N times along an offset vector"
    parameters: ClassVar[List[ShapeParameter]] = []  # complex args, YAML-only

    child: BaseShape
    count: int
    offset: Vec3

    # Pre-computed offsets matrix (count, 3) built in __post_init__
    _offsets: np.ndarray = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("count must be >= 1")
        ox, oy, oz = self.offset
        idx = np.arange(self.count, dtype=np.float64)  # shape (count,)
        self._offsets = np.stack([idx * ox, idx * oy, idx * oz], axis=1)  # (count, 3)

    def signed_distance(self, point: Vec3) -> float:
        p = np.array(point, dtype=np.float64)
        min_d = float("inf")
        ox, oy, oz = self.offset
        for i in range(self.count):
            local = (p[0] - i * ox, p[1] - i * oy, p[2] - i * oz)
            d = self.child.signed_distance(local)
            if d < min_d:
                min_d = d
        return min_d

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorised: broadcast offsets over points and take per-point min."""
        N = len(points)
        # result shape: (N,)
        result = np.full(N, np.inf)
        for i in range(self.count):
            offset_vec = self._offsets[i]  # (3,)
            local_pts = points - offset_vec  # (N, 3)
            d = self.child.signed_distance_batch(local_pts)
            result = np.minimum(result, d)
        return result

    def bounding_box(self) -> BoundingBox:
        cbb = self.child.bounding_box()
        ox, oy, oz = self.offset
        last = self.count - 1

        # The child bb shifted by 0 and by last * offset; union of the two
        x_vals = [cbb[0][0], cbb[1][0], cbb[0][0] + last * ox, cbb[1][0] + last * ox]
        y_vals = [cbb[0][1], cbb[1][1], cbb[0][1] + last * oy, cbb[1][1] + last * oy]
        z_vals = [cbb[0][2], cbb[1][2], cbb[0][2] + last * oz, cbb[1][2] + last * oz]

        return (
            (min(x_vals), min(y_vals), min(z_vals)),
            (max(x_vals), max(y_vals), max(z_vals)),
        )


# ---------------------------------------------------------------------------
# Rotation helpers for RadialArray
# ---------------------------------------------------------------------------

def _rotate_around_axis(
    points: np.ndarray,
    axis: np.ndarray,
    angle_rad: float,
    center: np.ndarray,
) -> np.ndarray:
    """Rotate (N,3) points around an axis through center by angle_rad (Rodrigues)."""
    p = points - center  # shift so center is origin
    k = axis / (np.linalg.norm(axis) + 1e-30)
    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)
    # Rodrigues: p' = p cos + (k × p) sin + k (k · p)(1 - cos)
    dot = (p * k).sum(axis=1, keepdims=True)  # (N, 1)
    cross = np.cross(k, p)                    # (N, 3)
    rotated = p * cos_a + cross * sin_a + k * dot * (1.0 - cos_a)
    return rotated + center


# ---------------------------------------------------------------------------
# RadialArray
# ---------------------------------------------------------------------------

@dataclass
class RadialArray(BaseShape):
    """
    Repeat a child shape evenly around an axis in a circle.

    Copies are placed at angles ``i * (2π / count)`` for ``i`` in
    ``range(count)``.  The query point is rotated by ``-i * (2π / count)``
    before being passed to the child SDF, so the child stays at its original
    position and the copies are implied.

    Args:
        child:  The shape to repeat.
        count:  Number of copies evenly distributed around the axis.
        axis:   The rotation axis, default (0, 1, 0) = Y axis.
        center: Center of rotation, default origin.
    """

    shape_name: ClassVar[str] = "radial_array"
    shape_description: ClassVar[str] = "Repeat a shape N times around an axis"
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    child: BaseShape
    count: int
    axis: Vec3 = (0.0, 1.0, 0.0)
    center: Vec3 = (0.0, 0.0, 0.0)

    _axis_np: np.ndarray = field(default=None, init=False, repr=False)
    _center_np: np.ndarray = field(default=None, init=False, repr=False)
    _step_rad: float = field(default=0.0, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("count must be >= 1")
        self._axis_np = np.array(self.axis, dtype=np.float64)
        norm = np.linalg.norm(self._axis_np)
        if norm < 1e-12:
            raise ValueError("axis must be a non-zero vector")
        self._axis_np /= norm
        self._center_np = np.array(self.center, dtype=np.float64)
        self._step_rad = 2.0 * math.pi / self.count

    def signed_distance(self, point: Vec3) -> float:
        p = np.array(point, dtype=np.float64)
        min_d = float("inf")
        for i in range(self.count):
            angle = -i * self._step_rad
            p_rot = _rotate_around_axis(
                p.reshape(1, 3), self._axis_np, angle, self._center_np
            )[0]
            d = self.child.signed_distance(tuple(p_rot))
            if d < min_d:
                min_d = d
        return min_d

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        N = len(points)
        result = np.full(N, np.inf)
        for i in range(self.count):
            angle = -i * self._step_rad
            p_rot = _rotate_around_axis(points, self._axis_np, angle, self._center_np)
            d = self.child.signed_distance_batch(p_rot)
            result = np.minimum(result, d)
        return result

    def bounding_box(self) -> BoundingBox:
        """Conservative AABB: a sphere of radius = max child extent around center."""
        cbb = self.child.bounding_box()
        # Max distance from child's center to any corner of its AABB
        corners = np.array([
            [cbb[0][0], cbb[0][1], cbb[0][2]],
            [cbb[1][0], cbb[0][1], cbb[0][2]],
            [cbb[0][0], cbb[1][1], cbb[0][2]],
            [cbb[1][0], cbb[1][1], cbb[0][2]],
            [cbb[0][0], cbb[0][1], cbb[1][2]],
            [cbb[1][0], cbb[0][1], cbb[1][2]],
            [cbb[0][0], cbb[1][1], cbb[1][2]],
            [cbb[1][0], cbb[1][1], cbb[1][2]],
        ])
        # Distance from center to each corner (as a rotation origin)
        dists = np.linalg.norm(corners - self._center_np, axis=1)
        radius = float(dists.max())
        cx, cy, cz = float(self._center_np[0]), float(self._center_np[1]), float(self._center_np[2])
        return (
            (cx - radius, cy - radius, cz - radius),
            (cx + radius, cy + radius, cz + radius),
        )


# ---------------------------------------------------------------------------
# Mirror
# ---------------------------------------------------------------------------

@dataclass
class Mirror(BaseShape):
    """
    Mirror a child shape across a cardinal plane through the origin.

    SDF = min(child(p), child(reflect(p))).

    The reflection is a sign flip on one axis:
      - plane="x": reflect x → -x
      - plane="y": reflect y → -y
      - plane="z": reflect z → -z

    Args:
        child: The shape to mirror.
        plane: One of "x", "y", "z".
    """

    shape_name: ClassVar[str] = "mirror"
    shape_description: ClassVar[str] = (
        "Mirror a shape across the X, Y, or Z plane through the origin"
    )
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    child: BaseShape
    plane: str = "x"

    def __post_init__(self) -> None:
        if self.plane not in ("x", "y", "z"):
            raise ValueError("plane must be 'x', 'y', or 'z'")

    def _reflect(self, point: Vec3) -> Vec3:
        x, y, z = point
        if self.plane == "x":
            return (-x, y, z)
        if self.plane == "y":
            return (x, -y, z)
        return (x, y, -z)  # "z"

    def _reflect_batch(self, points: np.ndarray) -> np.ndarray:
        reflected = points.copy()
        axis = {"x": 0, "y": 1, "z": 2}[self.plane]
        reflected[:, axis] = -reflected[:, axis]
        return reflected

    def signed_distance(self, point: Vec3) -> float:
        d1 = self.child.signed_distance(point)
        d2 = self.child.signed_distance(self._reflect(point))
        return min(d1, d2)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        d1 = self.child.signed_distance_batch(points)
        d2 = self.child.signed_distance_batch(self._reflect_batch(points))
        return np.minimum(d1, d2)

    def bounding_box(self) -> BoundingBox:
        cbb = self.child.bounding_box()
        # The reflected copy has the same extent on the mirrored axis
        axis_idx = {"x": 0, "y": 1, "z": 2}[self.plane]
        lo = list(cbb[0])
        hi = list(cbb[1])
        # Expand: mirror of [lo[a], hi[a]] around 0 is [-hi[a], -lo[a]]
        new_lo_a = min(lo[axis_idx], -hi[axis_idx])
        new_hi_a = max(hi[axis_idx], -lo[axis_idx])
        lo[axis_idx] = new_lo_a
        hi[axis_idx] = new_hi_a
        return (tuple(lo), tuple(hi))


# ---------------------------------------------------------------------------
# GridPattern
# ---------------------------------------------------------------------------

@dataclass
class GridPattern(BaseShape):
    """
    A 2-D grid of copies of a child shape in the XZ plane.

    Implemented as two nested LinearArrays (first along X, then along Z).

    Args:
        child:   The shape to tile.
        nx:      Number of copies along X.
        nz:      Number of copies along Z.
        spacing: (sx, sy, sz) spacing vector; only X and Z components are used
                 for the grid directions, but Y can offset vertical stacking.
    """

    shape_name: ClassVar[str] = "grid_pattern"
    shape_description: ClassVar[str] = "2-D grid of copies in the XZ plane"
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    child: BaseShape
    nx: int
    nz: int
    spacing: Vec3

    # Internal composed LinearArray
    _inner: LinearArray = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.nx < 1:
            raise ValueError("nx must be >= 1")
        if self.nz < 1:
            raise ValueError("nz must be >= 1")
        sx, sy, sz = self.spacing
        # Row of nz copies along Z
        row = LinearArray(self.child, count=self.nz, offset=(0.0, sy, sz))
        # nx rows along X
        self._inner = LinearArray(row, count=self.nx, offset=(sx, 0.0, 0.0))

    def signed_distance(self, point: Vec3) -> float:
        return self._inner.signed_distance(point)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        return self._inner.signed_distance_batch(points)

    def bounding_box(self) -> BoundingBox:
        return self._inner.bounding_box()
