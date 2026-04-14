"""
Heightmap shape: terrain surface defined by a 2D grid of height values.

HeightmapShape
--------------
Defines a terrain-like surface where every (x, z) column has a maximum
height determined by bilinear interpolation of a 2-D numpy array.

SDF convention:
  - positive  → above the terrain surface (outside / air)
  - negative  → below the terrain surface (inside / solid)
  - zero      → exactly on the surface

HeightmapShape.from_png
-----------------------
Lazy Pillow import; raises ImportError with a friendly install hint if Pillow
is not available.  Pillow is an *optional* dependency declared under the
``[preview]`` extras group in pyproject.toml.

ImagePaletteShape
-----------------
Skipped in v1.  The palette-to-block mapping requires knowing which
BlockState to assign per-pixel, which couples the shape layer to the
material/export layer — adding significant scope for limited value compared
to HeightmapShape.  A future version can add it as a free helper function
``image_to_block_dict(path, palette_map) -> dict[Vec3Int, BlockState]`` that
returns raw block data without subclassing BaseShape.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, List

import numpy as np

from ..core.shape import BaseShape, ShapeParameter
from ..core.types import Vec3, Vec3Int, BoundingBox


@dataclass
class HeightmapShape(BaseShape):
    """
    A terrain surface shape defined by a 2-D grid of normalized height values.

    The grid is laid out in the XZ plane.  ``heights[i, j]`` gives the
    normalised height [0, 1] at grid cell ``(i, j)``, where ``i`` maps to X
    and ``j`` maps to Z.

    The actual block height at a continuous (x, z) position is obtained by
    bilinear interpolation: ``h(x, z) = interp(heights) * height_scale``.

    The shape occupies the volume **below** that surface:
        signed_distance(p) = p.y − h(p.x, p.z)

    So blocks are generated wherever ``p.y <= h(p.x, p.z)`` (solid mode) or
    near the surface (shell mode).

    Args:
        heights:      2-D numpy array of shape ``(W, D)`` with values in [0, 1].
        width:        Physical extent along X (in blocks).
        depth:        Physical extent along Z (in blocks).
        height_scale: Maximum height in blocks (multiplied by heights values).
    """

    shape_name: ClassVar[str] = "heightmap"
    shape_description: ClassVar[str] = (
        "Terrain surface defined by a 2-D height grid (YAML-only)"
    )
    parameters: ClassVar[List[ShapeParameter]] = []  # YAML-only

    heights: np.ndarray   # shape (W, D), values in [0, 1]
    width: float
    depth: float
    height_scale: float = 1.0

    def __post_init__(self) -> None:
        if self.heights.ndim != 2:
            raise ValueError(
                f"heights must be a 2-D array; got shape {self.heights.shape}"
            )
        if self.width <= 0:
            raise ValueError("width must be positive")
        if self.depth <= 0:
            raise ValueError("depth must be positive")
        if self.height_scale <= 0:
            raise ValueError("height_scale must be positive")

    # ------------------------------------------------------------------
    # Bilinear interpolation helper
    # ------------------------------------------------------------------

    def _interp_height(self, x: float, z: float) -> float:
        """Bilinear interpolation of heights at continuous (x, z).

        The grid spans [0, width) × [0, depth) in XZ space (origin at corner).
        Out-of-bounds queries clamp to the nearest edge cell.
        """
        W, D = self.heights.shape

        # Map x,z from [0, width)×[0, depth) to grid indices [0, W-1]×[0, D-1]
        gx = x / self.width * (W - 1)
        gz = z / self.depth * (D - 1)

        # Clamp to valid range
        gx = max(0.0, min(W - 1 - 1e-9, gx))
        gz = max(0.0, min(D - 1 - 1e-9, gz))

        ix = int(gx)
        iz = int(gz)
        fx = gx - ix
        fz = gz - iz

        # Bilinear blend
        ix1 = min(ix + 1, W - 1)
        iz1 = min(iz + 1, D - 1)

        h00 = float(self.heights[ix,  iz])
        h10 = float(self.heights[ix1, iz])
        h01 = float(self.heights[ix,  iz1])
        h11 = float(self.heights[ix1, iz1])

        return (
            h00 * (1 - fx) * (1 - fz)
            + h10 * fx * (1 - fz)
            + h01 * (1 - fx) * fz
            + h11 * fx * fz
        ) * self.height_scale

    def _interp_height_batch(self, xs: np.ndarray, zs: np.ndarray) -> np.ndarray:
        """Vectorized bilinear interpolation for arrays of x, z."""
        W, D = self.heights.shape

        gx = xs / self.width * (W - 1)
        gz = zs / self.depth * (D - 1)

        gx = np.clip(gx, 0.0, W - 1 - 1e-9)
        gz = np.clip(gz, 0.0, D - 1 - 1e-9)

        ix = gx.astype(np.int64)
        iz = gz.astype(np.int64)
        fx = gx - ix
        fz = gz - iz

        ix1 = np.minimum(ix + 1, W - 1)
        iz1 = np.minimum(iz + 1, D - 1)

        h00 = self.heights[ix,  iz].astype(np.float64)
        h10 = self.heights[ix1, iz].astype(np.float64)
        h01 = self.heights[ix,  iz1].astype(np.float64)
        h11 = self.heights[ix1, iz1].astype(np.float64)

        interp = (
            h00 * (1 - fx) * (1 - fz)
            + h10 * fx * (1 - fz)
            + h01 * (1 - fx) * fz
            + h11 * fx * fz
        )
        return interp * self.height_scale

    # ------------------------------------------------------------------
    # BaseShape interface
    # ------------------------------------------------------------------

    def signed_distance(self, point: Vec3) -> float:
        x, y, z = point
        # Shift x,z so the grid origin is at (0, 0, 0)
        h = self._interp_height(x, z)
        return float(y) - h

    def signed_distance_batch(self, points: np.ndarray) -> np.ndarray:
        xs = points[:, 0]
        ys = points[:, 1]
        zs = points[:, 2]
        h = self._interp_height_batch(xs, zs)
        return ys - h

    def bounding_box(self) -> BoundingBox:
        max_h = float(np.max(self.heights)) * self.height_scale
        return (
            (0.0, 0.0, 0.0),
            (self.width, max_h, self.depth),
        )

    # ------------------------------------------------------------------
    # PNG factory (lazy Pillow import)
    # ------------------------------------------------------------------

    @classmethod
    def from_png(
        cls,
        path: str,
        width: float,
        depth: float,
        height_scale: float = 1.0,
    ) -> "HeightmapShape":
        """
        Load a grayscale PNG (or any Pillow-readable image) as a heightmap.

        The image is converted to grayscale and normalised to [0, 1].
        Pixel intensity 0 (black) → height 0; 255 (white) → height_scale.

        Args:
            path:         Path to the image file.
            width:        Physical width (X) in blocks.
            depth:        Physical depth (Z) in blocks.
            height_scale: Maximum height in blocks.

        Raises:
            ImportError: If Pillow is not installed.
        """
        try:
            from PIL import Image  # type: ignore[import]
        except ImportError:
            raise ImportError(
                "HeightmapShape.from_png requires Pillow. "
                "Install with: pip install 'litematica-framework[preview]'"
            )

        img = Image.open(path).convert("L")  # grayscale
        arr = np.array(img, dtype=np.float64) / 255.0  # shape (H, W) in PIL

        # PIL arrays are (rows=Y-pixel, cols=X-pixel).
        # We want heights[x_grid, z_grid] so transpose so that
        # axis 0 = X, axis 1 = Z.
        heights = arr.T  # shape (W, H) → (X-cells, Z-cells)

        return cls(heights=heights, width=width, depth=depth, height_scale=height_scale)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "type": "heightmap",
            "heights": self.heights.tolist(),
            "width": self.width,
            "depth": self.depth,
            "height_scale": self.height_scale,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HeightmapShape":
        heights = np.array(data["heights"], dtype=np.float64)
        return cls(
            heights=heights,
            width=float(data["width"]),
            depth=float(data["depth"]),
            height_scale=float(data.get("height_scale", 1.0)),
        )
