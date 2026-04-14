"""
Path, Sweep, and Loft shape implementations.

- Path: a polyline through 3D space (not a BaseShape itself, just data).
- Sweep: sweeps a profile BaseShape along a Path, with optional twist.
- Loft: interpolates between multiple profile BaseShapes along a Path.
  v1 limitation: profiles are selected by nearest path point, no blending.
  True cross-section interpolation is deferred to a future version.

Coordinate conventions:
- Each path segment defines a local frame where the segment direction is
  the local Z axis.  The profile is evaluated in the XY plane of that frame.
- Twist is applied around the local Z axis, linearly proportional to arc
  length from the start of the path.

YAML-only shapes: these shapes cannot be meaningfully constructed from
simple argparse CLI arguments (a Path cannot be expressed as a single
scalar), so they are marked yaml_only in SHAPE_REGISTRY usage.  They still
appear in `litematica list` for discoverability.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import ClassVar, Iterator, List, Tuple

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, Vec3Int, BoundingBox


# ---------------------------------------------------------------------------
# Path helper (not a BaseShape)
# ---------------------------------------------------------------------------

class Path:
    """
    A polyline through 3D space consumed by Sweep and Loft.

    Args:
        points: Ordered list of (x, y, z) control points.
        closed: If True the last segment connects back to the first point.
    """

    def __init__(self, points: List[Vec3], closed: bool = False) -> None:
        if len(points) < 2:
            raise ValueError("Path requires at least 2 points")
        self.points: List[Vec3] = list(points)
        self.closed = closed

    # ------------------------------------------------------------------
    # Core iteration
    # ------------------------------------------------------------------

    def segments(self) -> Iterator[Tuple[Vec3, Vec3]]:
        """Yield (start, end) tuples for each path segment."""
        pts = self.points
        for i in range(len(pts) - 1):
            yield pts[i], pts[i + 1]
        if self.closed:
            yield pts[-1], pts[0]

    def length(self) -> float:
        """Total arc length of the path."""
        total = 0.0
        for a, b in self.segments():
            dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            total += math.sqrt(dx * dx + dy * dy + dz * dz)
        return total

    # ------------------------------------------------------------------
    # Per-segment arc-length prefix sums (used by Sweep/Loft)
    # ------------------------------------------------------------------

    def _arc_lengths(self) -> List[float]:
        """Cumulative arc length at the START of each segment.

        Returns a list of length == number of segments, where index 0 = 0.0.
        """
        lengths: List[float] = []
        total = 0.0
        for a, b in self.segments():
            lengths.append(total)
            dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            total += math.sqrt(dx * dx + dy * dy + dz * dz)
        return lengths

    # ------------------------------------------------------------------
    # Bounding box utility (used by sweep/loft bounding_box)
    # ------------------------------------------------------------------

    def _point_bounds(self) -> BoundingBox:
        """AABB of all control points."""
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        zs = [p[2] for p in self.points]
        return (
            (min(xs), min(ys), min(zs)),
            (max(xs), max(ys), max(zs)),
        )


# ---------------------------------------------------------------------------
# Local frame helpers
# ---------------------------------------------------------------------------

def _rotation_matrix_align_z(seg_dir: np.ndarray) -> np.ndarray:
    """Return a 3x3 rotation matrix R such that R @ [0,0,1] == seg_dir.

    Uses Rodrigues' rotation formula from Z to seg_dir.
    If seg_dir is already ±Z, returns ±identity to avoid degenerate cross.
    """
    z = np.array([0.0, 0.0, 1.0])
    d = seg_dir / (np.linalg.norm(seg_dir) + 1e-30)

    cos_a = float(np.dot(z, d))
    cos_a = max(-1.0, min(1.0, cos_a))  # clamp for numerical safety

    if abs(cos_a - 1.0) < 1e-9:
        return np.eye(3)
    if abs(cos_a + 1.0) < 1e-9:
        # 180° rotation around X axis
        R = np.eye(3)
        R[1, 1] = -1.0
        R[2, 2] = -1.0
        return R

    axis = np.cross(z, d)
    axis /= np.linalg.norm(axis)
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    K = np.array([
        [0.0, -axis[2], axis[1]],
        [axis[2], 0.0, -axis[0]],
        [-axis[1], axis[0], 0.0],
    ])
    return np.eye(3) + sin_a * K + (1.0 - cos_a) * (K @ K)


def _twist_matrix_z(angle_rad: float) -> np.ndarray:
    """3x3 rotation around Z by angle_rad."""
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array([
        [c, -s, 0.0],
        [s,  c, 0.0],
        [0.0, 0.0, 1.0],
    ])


def _transform_to_segment_frame(
    point: np.ndarray,          # (3,) world point
    seg_start: np.ndarray,      # (3,)
    seg_dir: np.ndarray,        # (3,) unit vector
    R_align: np.ndarray,        # (3,3) pre-computed alignment rotation
    twist_rad: float,
) -> np.ndarray:
    """Map a world point into the local frame of a path segment.

    The local frame has its origin at the nearest point on the segment,
    and its Z axis along seg_dir.  An additional twist rotation is applied
    around Z proportional to progress along the path.
    """
    # Translate so segment start is origin
    local = point - seg_start

    # Project onto segment to find the nearest point, then compute the
    # transverse (XY) component in local frame
    seg_len = float(np.linalg.norm(seg_dir))
    if seg_len < 1e-12:
        return local

    # Remove the along-segment component so we get the transverse distance
    t = np.dot(local, seg_dir)
    transverse = local - t * seg_dir  # component perpendicular to seg

    # Rotate transverse into profile local frame using the inverse (transpose)
    # of R_align so that the profile XY plane is perpendicular to seg_dir
    local_transverse = R_align.T @ transverse

    # Apply twist around Z
    if abs(twist_rad) > 1e-9:
        Tz = _twist_matrix_z(-twist_rad)  # negative: rotate query into frame
        local_transverse = Tz @ local_transverse

    return local_transverse  # only XY matter for profile.signed_distance


# ---------------------------------------------------------------------------
# Sweep
# ---------------------------------------------------------------------------

@dataclass
class Sweep(BaseShape):
    """
    A profile shape swept along a 3D path with optional twist.

    The SDF at any point P is computed by:
      1. For each path segment, transform P into the segment's local frame
         (segment direction = local Z, profile XY plane is perpendicular).
      2. Evaluate profile.signed_distance on the local (x, y) position,
         clamping the Z contribution based on proximity to the segment.
      3. Return the minimum over all segments.

    Twist is distributed linearly along the total arc length so the profile
    rotates smoothly end-to-end.

    v1 note: implemented as a scalar loop over segments; adequate for paths
    with < ~50 segments and profiles voxelizing in < ~10³ space.

    Args:
        profile: A BaseShape whose XY cross-section defines the swept shape.
                 The Z dimension of the profile is ignored during sweep.
        path:    The polyline to sweep along.
        twist:   Total twist (degrees) from path start to path end.
    """

    shape_name: ClassVar[str] = "sweep"
    shape_description: ClassVar[str] = (
        "Profile shape swept along a polyline path (YAML-only)"
    )
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    profile: BaseShape
    path: Path
    twist: float = 0.0  # degrees total twist

    # Cached per-segment data built in __post_init__
    _seg_starts: List[np.ndarray] = field(default_factory=list, repr=False)
    _seg_dirs: List[np.ndarray] = field(default_factory=list, repr=False)
    _seg_lens: List[float] = field(default_factory=list, repr=False)
    _seg_R: List[np.ndarray] = field(default_factory=list, repr=False)
    _arc_at_seg: List[float] = field(default_factory=list, repr=False)
    _total_len: float = field(default=0.0, repr=False)

    def __post_init__(self) -> None:
        segs = list(self.path.segments())
        arc_lengths = self.path._arc_lengths()
        self._total_len = self.path.length()

        self._seg_starts = []
        self._seg_dirs = []
        self._seg_lens = []
        self._seg_R = []
        self._arc_at_seg = list(arc_lengths)

        for (a, b) in segs:
            a_np = np.array(a, dtype=np.float64)
            b_np = np.array(b, dtype=np.float64)
            diff = b_np - a_np
            seg_len = float(np.linalg.norm(diff))
            if seg_len < 1e-12:
                seg_len = 1e-12
            seg_dir = diff / seg_len

            self._seg_starts.append(a_np)
            self._seg_dirs.append(seg_dir)
            self._seg_lens.append(seg_len)
            self._seg_R.append(_rotation_matrix_align_z(seg_dir))

    def _sdf_at_segment(
        self,
        point: np.ndarray,
        seg_idx: int,
        arc_at_seg: float,
    ) -> float:
        """Evaluate the profile SDF for point relative to one path segment."""
        a = self._seg_starts[seg_idx]
        d = self._seg_dirs[seg_idx]
        seg_len = self._seg_lens[seg_idx]
        R = self._seg_R[seg_idx]

        # Progress along segment [0, seg_len]
        t = float(np.dot(point - a, d))
        t_clamped = max(0.0, min(seg_len, t))

        # Nearest point on segment
        nearest = a + t_clamped * d

        # Vector from nearest to point (transverse distance)
        local_vec = point - nearest

        # Rotate into segment local XY frame
        local_transverse = R.T @ local_vec

        # Twist angle at this segment's arc position
        twist_rad = 0.0
        if abs(self.twist) > 1e-9 and self._total_len > 1e-12:
            frac = arc_at_seg / self._total_len
            twist_rad = math.radians(self.twist * frac)
            Tz = _twist_matrix_z(-twist_rad)
            local_transverse = Tz @ local_transverse

        # Evaluate profile in (x, y, 0) — ignore Z in profile space
        profile_pt: Vec3 = (
            float(local_transverse[0]),
            float(local_transverse[1]),
            0.0,
        )
        return self.profile.signed_distance(profile_pt)

    def signed_distance(self, point: Vec3) -> float:
        p = np.array(point, dtype=np.float64)
        min_d = float("inf")
        for i, arc in enumerate(self._arc_at_seg):
            d = self._sdf_at_segment(p, i, arc)
            if d < min_d:
                min_d = d
        return min_d

    def bounding_box(self) -> BoundingBox:
        """
        Conservative AABB: union of per-segment AABBs, each padded by the
        profile's bounding-box radius (max extent in XY).
        """
        pbb = self.profile.bounding_box()
        profile_radius = max(
            abs(pbb[0][0]), abs(pbb[1][0]),
            abs(pbb[0][1]), abs(pbb[1][1]),
        ) + 1.0  # +1 for voxelization fudge

        path_bb = self.path._point_bounds()
        pad = profile_radius
        return (
            (path_bb[0][0] - pad, path_bb[0][1] - pad, path_bb[0][2] - pad),
            (path_bb[1][0] + pad, path_bb[1][1] + pad, path_bb[1][2] + pad),
        )

    def to_dict(self) -> dict:
        return {
            "type": "sweep",
            "path_points": [list(p) for p in self.path.points],
            "path_closed": self.path.closed,
            "twist": self.twist,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Sweep":
        from ..shapes import SHAPE_REGISTRY  # avoid circular at module level
        profile_data = data.get("profile", {})
        profile_type = profile_data.get("type", "box")
        profile = SHAPE_REGISTRY[profile_type].from_dict(profile_data)
        pts = [tuple(p) for p in data["path_points"]]
        path = Path(pts, closed=data.get("path_closed", False))
        return cls(profile=profile, path=path, twist=data.get("twist", 0.0))


# ---------------------------------------------------------------------------
# Loft
# ---------------------------------------------------------------------------

@dataclass
class Loft(BaseShape):
    """
    Sweeps multiple profile cross-sections along a path, selecting the nearest
    profile for each path segment.

    v1 limitation: no blending between adjacent profiles — each path point
    maps to its nearest profile by index.  True interpolation (mixing SDFs
    by parametric position) is deferred to a future version.

    Args:
        profiles: List of BaseShape profiles, distributed evenly along path.
        path:     The polyline to loft along.
    """

    shape_name: ClassVar[str] = "loft"
    shape_description: ClassVar[str] = (
        "Multiple profiles lofted along a polyline path (YAML-only)"
    )
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    profiles: List[BaseShape]
    path: Path

    _seg_starts: List[np.ndarray] = field(default_factory=list, repr=False)
    _seg_dirs: List[np.ndarray] = field(default_factory=list, repr=False)
    _seg_lens: List[float] = field(default_factory=list, repr=False)
    _seg_R: List[np.ndarray] = field(default_factory=list, repr=False)
    _seg_profile: List[BaseShape] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if not self.profiles:
            raise ValueError("Loft requires at least one profile")

        segs = list(self.path.segments())
        n_segs = len(segs)
        n_profiles = len(self.profiles)

        self._seg_starts = []
        self._seg_dirs = []
        self._seg_lens = []
        self._seg_R = []
        self._seg_profile = []

        for i, (a, b) in enumerate(segs):
            a_np = np.array(a, dtype=np.float64)
            b_np = np.array(b, dtype=np.float64)
            diff = b_np - a_np
            seg_len = float(np.linalg.norm(diff))
            if seg_len < 1e-12:
                seg_len = 1e-12
            seg_dir = diff / seg_len

            # Pick nearest profile by index fraction
            profile_idx = round(i / max(n_segs - 1, 1) * (n_profiles - 1))
            profile_idx = max(0, min(n_profiles - 1, profile_idx))

            self._seg_starts.append(a_np)
            self._seg_dirs.append(seg_dir)
            self._seg_lens.append(seg_len)
            self._seg_R.append(_rotation_matrix_align_z(seg_dir))
            self._seg_profile.append(self.profiles[profile_idx])

    def signed_distance(self, point: Vec3) -> float:
        p = np.array(point, dtype=np.float64)
        min_d = float("inf")
        for i in range(len(self._seg_starts)):
            a = self._seg_starts[i]
            d = self._seg_dirs[i]
            seg_len = self._seg_lens[i]
            R = self._seg_R[i]
            profile = self._seg_profile[i]

            t = float(np.dot(p - a, d))
            t_clamped = max(0.0, min(seg_len, t))
            nearest = a + t_clamped * d
            local_vec = p - nearest
            local_transverse = R.T @ local_vec

            profile_pt: Vec3 = (
                float(local_transverse[0]),
                float(local_transverse[1]),
                0.0,
            )
            dist = profile.signed_distance(profile_pt)
            if dist < min_d:
                min_d = dist
        return min_d

    def bounding_box(self) -> BoundingBox:
        max_radius = 0.0
        for prof in self.profiles:
            pbb = prof.bounding_box()
            r = max(
                abs(pbb[0][0]), abs(pbb[1][0]),
                abs(pbb[0][1]), abs(pbb[1][1]),
            )
            if r > max_radius:
                max_radius = r
        max_radius += 1.0

        path_bb = self.path._point_bounds()
        pad = max_radius
        return (
            (path_bb[0][0] - pad, path_bb[0][1] - pad, path_bb[0][2] - pad),
            (path_bb[1][0] + pad, path_bb[1][1] + pad, path_bb[1][2] + pad),
        )

    def to_dict(self) -> dict:
        return {
            "type": "loft",
            "path_points": [list(p) for p in self.path.points],
            "path_closed": self.path.closed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Loft":
        from ..shapes import SHAPE_REGISTRY
        profiles = []
        for p in data.get("profiles", []):
            profiles.append(SHAPE_REGISTRY[p["type"]].from_dict(p))
        pts = [tuple(p) for p in data["path_points"]]
        path = Path(pts, closed=data.get("path_closed", False))
        return cls(profiles=profiles, path=path)
