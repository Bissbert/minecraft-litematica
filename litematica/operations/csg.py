"""
Constructive Solid Geometry (CSG) operations.

CSG allows combining simple shapes into complex geometry using
boolean operations:
- Union: Combine multiple shapes
- Intersection: Keep only where shapes overlap
- Difference: Subtract shapes from a base

All CSG operations work with Signed Distance Functions (SDFs):
- Union: min(sdf_a, sdf_b) - inside if inside any shape
- Intersection: max(sdf_a, sdf_b) - inside only if inside all shapes
- Difference: max(sdf_a, -sdf_b) - inside if inside a but outside b
"""

from dataclasses import dataclass
from typing import ClassVar, List

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, BoundingBox
from ..core.transform import Transform


@dataclass
class TransformedShape(BaseShape):
    """
    A shape with an applied transformation.

    The transformation is applied by transforming query points into
    the local coordinate system of the wrapped shape.

    Parameters:
        shape: The base shape to transform
        transform: The transformation to apply
    """

    shape_name: ClassVar[str] = "transformed"
    shape_description: ClassVar[str] = "A shape with applied transformation"
    parameters: ClassVar[List[ShapeParameter]] = []

    shape: BaseShape
    transform: Transform

    def __post_init__(self):
        # Cache the inverse Transform once so per-voxel SDF queries don't
        # redo np.linalg.inv every call (Transform itself also caches its
        # inverse matrix; this avoids the wrapper allocation as well).
        self._inverse: Transform = self.transform.inverse()

    def signed_distance(self, point: Vec3) -> float:
        """
        Compute SDF by transforming point to local space.

        We apply the inverse transform to the query point, then
        evaluate the original shape's SDF.
        """
        local_point = self._inverse.apply(point)
        return self.shape.signed_distance(local_point)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """
        Vectorized SDF: apply inverse transform to all points, then batch-evaluate child.

        The inverse matrix is cached in __post_init__ so this is cheap to call
        repeatedly during voxelization.
        """
        m = self._inverse._inverse_matrix  # This is the original forward matrix
        # Actually we want the inverse: self._inverse.matrix
        inv_m = self._inverse.matrix  # 4x4

        # Homogeneous coordinates: (N, 4)
        ones = np.ones((len(points), 1), dtype=np.float64)
        pts_h = np.concatenate([points.astype(np.float64), ones], axis=1)

        # Transform: (N, 4) @ (4, 4)^T  →  (N, 4)
        local_h = pts_h @ inv_m.T

        # Drop homogeneous coordinate
        local_pts = local_h[:, :3]

        return self.shape.signed_distance_batch(local_pts)

    def bounding_box(self) -> BoundingBox:
        """
        Compute transformed bounding box.

        Transform all 8 corners of the original bounding box and
        find the new axis-aligned bounds.
        """
        (min_pt, max_pt) = self.shape.bounding_box()

        # Generate all 8 corners
        corners = [
            (min_pt[0], min_pt[1], min_pt[2]),
            (min_pt[0], min_pt[1], max_pt[2]),
            (min_pt[0], max_pt[1], min_pt[2]),
            (min_pt[0], max_pt[1], max_pt[2]),
            (max_pt[0], min_pt[1], min_pt[2]),
            (max_pt[0], min_pt[1], max_pt[2]),
            (max_pt[0], max_pt[1], min_pt[2]),
            (max_pt[0], max_pt[1], max_pt[2]),
        ]

        # Transform each corner
        transformed = [self.transform.apply(c) for c in corners]

        # Find new bounds
        min_x = min(p[0] for p in transformed)
        min_y = min(p[1] for p in transformed)
        min_z = min(p[2] for p in transformed)
        max_x = max(p[0] for p in transformed)
        max_y = max(p[1] for p in transformed)
        max_z = max(p[2] for p in transformed)

        return ((min_x, min_y, min_z), (max_x, max_y, max_z))


@dataclass
class Union(BaseShape):
    """
    CSG Union: Combine multiple shapes.

    A point is inside the union if it's inside ANY of the shapes.
    SDF: min(sdf_a, sdf_b, ...)

    Parameters:
        shapes: List of shapes to combine
    """

    shape_name: ClassVar[str] = "union"
    shape_description: ClassVar[str] = "Union (combination) of multiple shapes"
    parameters: ClassVar[List[ShapeParameter]] = []

    shapes: List[BaseShape]

    def __post_init__(self):
        """Validate that we have at least one shape."""
        if not self.shapes:
            raise ValueError("Union requires at least one shape")

    def signed_distance(self, point: Vec3) -> float:
        """
        Union SDF: minimum of all component SDFs.

        A point is inside the union if its distance to any shape is negative.
        """
        return min(s.signed_distance(point) for s in self.shapes)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """
        Vectorized Union SDF with AABB pruning.

        Each child shape is evaluated only on the points that fall inside its
        bounding box (plus a 2-block pad matching the voxelize pad).  Points
        outside all child AABBs receive +inf, which correctly means "outside".
        """
        N = len(points)
        result = np.full(N, np.inf)

        for shape in self.shapes:
            (bb_min, bb_max) = shape.bounding_box()

            # Pad to match voxelize padding so we don't miss surface points
            pad = 2
            lo = np.array([bb_min[0] - pad, bb_min[1] - pad, bb_min[2] - pad])
            hi = np.array([bb_max[0] + pad, bb_max[1] + pad, bb_max[2] + pad])

            # Mask: points inside the (padded) child AABB
            inside_aabb = np.all((points >= lo) & (points <= hi), axis=1)

            if not np.any(inside_aabb):
                continue

            # Evaluate this child only on the subset
            subset = points[inside_aabb]
            child_dists = shape.signed_distance_batch(subset)

            # Update running minimum for the subset
            result[inside_aabb] = np.minimum(result[inside_aabb], child_dists)

        return result

    def bounding_box(self) -> BoundingBox:
        """
        Union bounding box: encompasses all component boxes.
        """
        boxes = [s.bounding_box() for s in self.shapes]
        min_x = min(b[0][0] for b in boxes)
        min_y = min(b[0][1] for b in boxes)
        min_z = min(b[0][2] for b in boxes)
        max_x = max(b[1][0] for b in boxes)
        max_y = max(b[1][1] for b in boxes)
        max_z = max(b[1][2] for b in boxes)
        return ((min_x, min_y, min_z), (max_x, max_y, max_z))


@dataclass
class Intersection(BaseShape):
    """
    CSG Intersection: Keep only overlapping regions.

    A point is inside the intersection if it's inside ALL shapes.
    SDF: max(sdf_a, sdf_b, ...)

    Parameters:
        shapes: List of shapes to intersect
    """

    shape_name: ClassVar[str] = "intersection"
    shape_description: ClassVar[str] = "Intersection of multiple shapes"
    parameters: ClassVar[List[ShapeParameter]] = []

    shapes: List[BaseShape]

    def __post_init__(self):
        """Validate that we have at least one shape."""
        if not self.shapes:
            raise ValueError("Intersection requires at least one shape")

    def signed_distance(self, point: Vec3) -> float:
        """
        Intersection SDF: maximum of all component SDFs.

        A point is inside only if all SDFs are negative.
        """
        return max(s.signed_distance(point) for s in self.shapes)

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """
        Vectorized Intersection SDF.

        Short-circuits to +inf when the bounding box overlap is empty
        (reusing the sentinel already returned by bounding_box()).
        """
        N = len(points)

        # Short-circuit: if bounding_box() returned the empty sentinel, no overlap.
        (bb_min, bb_max) = self.bounding_box()
        if bb_min == (0, 0, 0) and bb_max == (0, 0, 0):
            # Check if it's genuinely empty (all shapes have disjoint AABBs)
            boxes = [s.bounding_box() for s in self.shapes]
            real_min_x = max(b[0][0] for b in boxes)
            real_min_y = max(b[0][1] for b in boxes)
            real_min_z = max(b[0][2] for b in boxes)
            real_max_x = min(b[1][0] for b in boxes)
            real_max_y = min(b[1][1] for b in boxes)
            real_max_z = min(b[1][2] for b in boxes)
            if real_min_x > real_max_x or real_min_y > real_max_y or real_min_z > real_max_z:
                return np.full(N, np.inf)

        # General case: max reduction over all children
        result = self.shapes[0].signed_distance_batch(points)
        for shape in self.shapes[1:]:
            result = np.maximum(result, shape.signed_distance_batch(points))
        return result

    def bounding_box(self) -> BoundingBox:
        """
        Intersection bounding box: smallest box that could contain result.

        The intersection can only be inside the overlap of all boxes.
        """
        boxes = [s.bounding_box() for s in self.shapes]
        min_x = max(b[0][0] for b in boxes)
        min_y = max(b[0][1] for b in boxes)
        min_z = max(b[0][2] for b in boxes)
        max_x = min(b[1][0] for b in boxes)
        max_y = min(b[1][1] for b in boxes)
        max_z = min(b[1][2] for b in boxes)

        # Handle case where there's no overlap
        if min_x > max_x or min_y > max_y or min_z > max_z:
            return ((0, 0, 0), (0, 0, 0))

        return ((min_x, min_y, min_z), (max_x, max_y, max_z))


@dataclass
class Difference(BaseShape):
    """
    CSG Difference: Subtract shapes from a base shape.

    A point is inside the result if it's inside the base AND
    outside all subtracted shapes.
    SDF: max(sdf_base, -sdf_subtract_1, -sdf_subtract_2, ...)

    Parameters:
        base: The shape to subtract from
        subtract: List of shapes to subtract
    """

    shape_name: ClassVar[str] = "difference"
    shape_description: ClassVar[str] = "Subtract shapes from a base shape"
    parameters: ClassVar[List[ShapeParameter]] = []

    base: BaseShape
    subtract: List[BaseShape]

    def __post_init__(self):
        """Validate that we have at least one shape to subtract."""
        if not self.subtract:
            raise ValueError("Difference requires at least one shape to subtract")

    def signed_distance(self, point: Vec3) -> float:
        """
        Difference SDF: max of base with negated subtraction SDFs.

        Negating an SDF inverts inside/outside, so we keep points that
        are inside the base but outside the subtracted shapes.
        """
        result = self.base.signed_distance(point)
        for s in self.subtract:
            # Negate the SDF to create "outside" of the subtracted shape
            result = max(result, -s.signed_distance(point))
        return result

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        """Vectorized Difference SDF: max(base, -subtract_1, -subtract_2, ...)."""
        result = self.base.signed_distance_batch(points)
        for s in self.subtract:
            result = np.maximum(result, -s.signed_distance_batch(points))
        return result

    def bounding_box(self) -> BoundingBox:
        """
        Difference bounding box: same as base shape.

        Subtraction can only remove material, so the result fits
        within the base's bounding box.
        """
        return self.base.bounding_box()
