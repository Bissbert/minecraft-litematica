"""
3D transformation system using 4x4 homogeneous matrices.

Supports:
- Translation
- Rotation (around X, Y, Z axes)
- Uniform and non-uniform scaling
- Composition of transforms

Note on non-uniform scaling: SDF-based shapes assume Euclidean distance.
A non-uniform scale changes distances by a non-constant factor and will
corrupt the SDF semantics of any wrapped shape. Prefer uniform scaling
(``Transform.scale(s)``) when wrapping shapes for CSG.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import math
from typing import Self

import numpy as np

from .types import Vec3


@dataclass
class Transform:
    """
    A 3D transformation represented as a 4x4 homogeneous matrix.

    Transformations can be composed using the `then()` method:
        combined = rotate_x.then(translate)  # First rotate, then translate

    Points are transformed using `apply()`:
        world_point = transform.apply(local_point)

    The inverse can be used to transform from world to local space:
        local_point = transform.apply_inverse(world_point)

    The inverse matrix is cached on construction, so repeated calls to
    ``apply_inverse`` (e.g. during voxelization) are cheap.
    """

    matrix: np.ndarray = field(default_factory=lambda: np.eye(4, dtype=np.float64))

    def __post_init__(self):
        """Validate the matrix shape and cache the inverse."""
        if not isinstance(self.matrix, np.ndarray):
            self.matrix = np.array(self.matrix, dtype=np.float64)
        if self.matrix.shape != (4, 4):
            raise ValueError(f"Transform matrix must be 4x4, got {self.matrix.shape}")
        # Cache inverse to avoid recomputing per apply_inverse call.
        self._inverse_matrix: np.ndarray = np.linalg.inv(self.matrix)

    @classmethod
    def identity(cls) -> Self:
        """Create an identity transform (no transformation)."""
        return cls(np.eye(4, dtype=np.float64))

    @classmethod
    def translation(cls, x: float, y: float, z: float) -> Self:
        """Create a translation transform."""
        m = np.eye(4, dtype=np.float64)
        m[0, 3] = x
        m[1, 3] = y
        m[2, 3] = z
        return cls(m)

    @classmethod
    def rotation_x(cls, angle_deg: float) -> Self:
        """Create a rotation around the X axis (degrees)."""
        rad = math.radians(angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        m = np.eye(4, dtype=np.float64)
        m[1, 1] = c
        m[1, 2] = -s
        m[2, 1] = s
        m[2, 2] = c
        return cls(m)

    @classmethod
    def rotation_y(cls, angle_deg: float) -> Self:
        """Create a rotation around the Y axis (degrees)."""
        rad = math.radians(angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        m = np.eye(4, dtype=np.float64)
        m[0, 0] = c
        m[0, 2] = s
        m[2, 0] = -s
        m[2, 2] = c
        return cls(m)

    @classmethod
    def rotation_z(cls, angle_deg: float) -> Self:
        """Create a rotation around the Z axis (degrees)."""
        rad = math.radians(angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        m = np.eye(4, dtype=np.float64)
        m[0, 0] = c
        m[0, 1] = -s
        m[1, 0] = s
        m[1, 1] = c
        return cls(m)

    @classmethod
    def scale(cls, sx: float, sy: float | None = None, sz: float | None = None) -> Self:
        """
        Create a scaling transform.

        Args:
            sx: Scale factor for X (or uniform scale if sy/sz not provided)
            sy: Scale factor for Y (defaults to sx)
            sz: Scale factor for Z (defaults to sx)
        """
        if sy is None:
            sy = sx
        if sz is None:
            sz = sx
        m = np.eye(4, dtype=np.float64)
        m[0, 0] = sx
        m[1, 1] = sy
        m[2, 2] = sz
        return cls(m)

    @classmethod
    def from_rotation_xyz(cls, x_deg: float, y_deg: float, z_deg: float) -> Self:
        """Create a combined rotation: first X, then Y, then Z."""
        return (
            cls.rotation_x(x_deg)
            .then(cls.rotation_y(y_deg))
            .then(cls.rotation_z(z_deg))
        )

    def then(self, other: "Transform") -> Self:
        """Compose transforms: apply self first, then other."""
        return Transform(other.matrix @ self.matrix)

    def inverse(self) -> Self:
        """Return a Transform that undoes this transformation."""
        return Transform(self._inverse_matrix.copy())

    def is_identity(self, tol: float = 1e-9) -> bool:
        """Return True if this transform is (approximately) the identity."""
        return bool(np.allclose(self.matrix, np.eye(4), atol=tol))

    def apply(self, point: Vec3) -> Vec3:
        """Apply transformation to a point."""
        m = self.matrix
        x, y, z = point
        return (
            float(m[0, 0] * x + m[0, 1] * y + m[0, 2] * z + m[0, 3]),
            float(m[1, 0] * x + m[1, 1] * y + m[1, 2] * z + m[1, 3]),
            float(m[2, 0] * x + m[2, 1] * y + m[2, 2] * z + m[2, 3]),
        )

    def apply_inverse(self, point: Vec3) -> Vec3:
        """Apply inverse transformation to a point (uses cached inverse)."""
        m = self._inverse_matrix
        x, y, z = point
        return (
            float(m[0, 0] * x + m[0, 1] * y + m[0, 2] * z + m[0, 3]),
            float(m[1, 0] * x + m[1, 1] * y + m[1, 2] * z + m[1, 3]),
            float(m[2, 0] * x + m[2, 1] * y + m[2, 2] * z + m[2, 3]),
        )

    def to_dict(self) -> dict:
        """
        Serialize to a dictionary.

        Emits a decomposed ``{"translate": [...]}`` form when the matrix is
        a pure translation; otherwise falls back to the raw 4x4 matrix.
        """
        m = self.matrix
        # Pure translation: linear part equals identity.
        if np.allclose(m[:3, :3], np.eye(3)):
            tx, ty, tz = float(m[0, 3]), float(m[1, 3]), float(m[2, 3])
            if tx == 0 and ty == 0 and tz == 0:
                return {}
            return {"translate": [tx, ty, tz]}
        return {"matrix": m.tolist()}

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        """Deserialize from dictionary (matrix or decomposed form)."""
        if "matrix" in data:
            return cls(np.array(data["matrix"], dtype=np.float64))

        # Support decomposed format for readability
        t = cls.identity()
        if "translate" in data:
            tx, ty, tz = data["translate"]
            t = t.then(cls.translation(tx, ty, tz))
        if "rotate_x" in data:
            t = t.then(cls.rotation_x(data["rotate_x"]))
        if "rotate_y" in data:
            t = t.then(cls.rotation_y(data["rotate_y"]))
        if "rotate_z" in data:
            t = t.then(cls.rotation_z(data["rotate_z"]))
        if "scale" in data:
            s = data["scale"]
            if isinstance(s, (int, float)):
                t = t.then(cls.scale(s))
            else:
                t = t.then(cls.scale(*s))
        return t
