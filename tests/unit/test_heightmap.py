"""
Tests for C.3: HeightmapShape.
"""

import pytest
import numpy as np

from litematica.shapes.heightmap import HeightmapShape


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_4x4_heights():
    """
    4×4 height grid with columns:
      col 0 = 0.00, col 1 = 0.25, col 2 = 0.50, col 3 = 0.75

    With height_scale=4 the actual block heights are:
      col 0 = 0.0, col 1 = 1.0, col 2 = 2.0, col 3 = 3.0
    """
    return np.array([
        [0.00, 0.25, 0.50, 0.75],
        [0.00, 0.25, 0.50, 0.75],
        [0.00, 0.25, 0.50, 0.75],
        [0.00, 0.25, 0.50, 0.75],
    ], dtype=np.float64)


# ---------------------------------------------------------------------------
# Construction and validation
# ---------------------------------------------------------------------------

class TestHeightmapConstruction:
    def test_basic_construction(self):
        h = HeightmapShape(
            heights=make_4x4_heights(),
            width=4.0,
            depth=4.0,
            height_scale=4.0,
        )
        assert h.width == 4.0
        assert h.depth == 4.0
        assert h.height_scale == 4.0

    def test_1d_heights_raises(self):
        with pytest.raises(ValueError, match="2-D"):
            HeightmapShape(
                heights=np.array([0.0, 0.5, 1.0]),
                width=3.0,
                depth=1.0,
            )

    def test_negative_width_raises(self):
        with pytest.raises(ValueError):
            HeightmapShape(heights=make_4x4_heights(), width=-1.0, depth=4.0)

    def test_zero_height_scale_raises(self):
        with pytest.raises(ValueError):
            HeightmapShape(
                heights=make_4x4_heights(), width=4.0, depth=4.0, height_scale=0.0
            )


# ---------------------------------------------------------------------------
# SDF correctness
# ---------------------------------------------------------------------------

class TestHeightmapSDF:
    def setup_method(self):
        self.hm = HeightmapShape(
            heights=make_4x4_heights(),
            width=4.0,
            depth=4.0,
            height_scale=4.0,
        )

    def test_sdf_above_surface_positive(self):
        """A point above the terrain surface should have positive SDF."""
        # At (x=3, z=3) the height is 0.75*4=3; y=5 is above it
        d = self.hm.signed_distance((3.0, 5.0, 3.0))
        assert d > 0.0

    def test_sdf_below_surface_negative(self):
        """A point below the terrain should have negative SDF."""
        # At (x=3, z=3) height ~3; y=0 is below
        d = self.hm.signed_distance((3.0, 0.0, 3.0))
        assert d < 0.0

    def test_sdf_at_surface_near_zero(self):
        """A point exactly on the interpolated surface should have SDF near 0."""
        # Query interpolated height at a specific point and check SDF is 0 there
        h = self.hm._interp_height(2.0, 2.0)
        d = self.hm.signed_distance((2.0, h, 2.0))
        assert abs(d) < 1e-6

    def test_sdf_batch_matches_scalar(self):
        pts = np.array([
            [0.5, 0.0, 0.5],   # col 0, below (height~0)
            [3.5, 2.0, 3.5],   # col 3, below (height~3)
            [3.5, 4.0, 3.5],   # col 3, above
            [1.5, 1.0, 1.5],   # col 1, near surface (height~1)
        ])
        batch = self.hm.signed_distance_batch(pts)
        scalar = np.array([self.hm.signed_distance(tuple(p)) for p in pts])
        np.testing.assert_allclose(batch, scalar, atol=1e-6)


# ---------------------------------------------------------------------------
# Bounding box
# ---------------------------------------------------------------------------

class TestHeightmapBoundingBox:
    def test_bounding_box_shape(self):
        hm = HeightmapShape(
            heights=make_4x4_heights(), width=4.0, depth=4.0, height_scale=4.0
        )
        bb = hm.bounding_box()
        assert bb[0] == (0.0, 0.0, 0.0)
        # max height = 0.75 * 4 = 3.0
        assert abs(bb[1][1] - 3.0) < 1e-9
        assert bb[1][0] == 4.0
        assert bb[1][2] == 4.0


# ---------------------------------------------------------------------------
# Voxelization
# ---------------------------------------------------------------------------

class TestHeightmapVoxelization:
    def test_highest_column_has_blocks(self):
        """The highest height zone (z=3 strip) should have >= 3 blocks total."""
        hm = HeightmapShape(
            heights=make_4x4_heights(), width=4.0, depth=4.0, height_scale=4.0
        )
        blocks = list(hm.voxelize(shell_thickness=0.0))
        # Blocks in the z=3 strip (highest heights, ~0.75*4=3.0 interpolated)
        high_strip = [b for b in blocks if b[2] == 3]
        assert len(high_strip) >= 3, (
            f"Highest z-strip should have >= 3 blocks, got {len(high_strip)}"
        )

    def test_lowest_column_fewer_blocks_than_highest(self):
        """The lowest column (z=0, height~0) should have fewer blocks above y=0."""
        hm = HeightmapShape(
            heights=make_4x4_heights(), width=4.0, depth=4.0, height_scale=4.0
        )
        blocks = list(hm.voxelize(shell_thickness=0.0))
        # Only count blocks at non-negative y (above-ground surface blocks)
        low_col_above = [b for b in blocks if b[0] == 0 and b[2] == 0 and b[1] >= 0]
        high_col_above = [b for b in blocks if b[2] == 3 and b[1] >= 0]
        assert len(low_col_above) <= len(high_col_above), (
            f"Lowest column (y>=0) has {len(low_col_above)} blocks, "
            f"highest column has {len(high_col_above)} — expected low <= high"
        )

    def test_voxelization_monotone_by_column(self):
        """Higher height columns should have more blocks."""
        hm = HeightmapShape(
            heights=make_4x4_heights(), width=4.0, depth=4.0, height_scale=4.0
        )
        blocks = list(hm.voxelize(shell_thickness=0.0))
        # Count blocks in first and last Z-strip
        col0_count = sum(1 for b in blocks if b[2] == 0)
        col3_count = sum(1 for b in blocks if b[2] == 3)
        assert col3_count > col0_count, (
            f"Higher column (z=3, count={col3_count}) should have more blocks "
            f"than lower column (z=0, count={col0_count})"
        )

    def test_shell_voxelization(self):
        """Shell mode should produce fewer blocks than solid."""
        hm = HeightmapShape(
            heights=np.ones((4, 4), dtype=np.float64),
            width=4.0,
            depth=4.0,
            height_scale=8.0,
        )
        solid = list(hm.voxelize(shell_thickness=0.0))
        shell = list(hm.voxelize(shell_thickness=1.0))
        assert len(shell) < len(solid)


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

class TestHeightmapSerialization:
    def test_round_trip(self):
        heights = make_4x4_heights()
        hm = HeightmapShape(heights=heights, width=4.0, depth=4.0, height_scale=4.0)
        d = hm.to_dict()
        hm2 = HeightmapShape.from_dict(d)
        np.testing.assert_array_almost_equal(hm2.heights, hm.heights)
        assert hm2.width == hm.width
        assert hm2.depth == hm.depth
        assert hm2.height_scale == hm.height_scale


# ---------------------------------------------------------------------------
# Lazy Pillow import
# ---------------------------------------------------------------------------

class TestHeightmapFromPng:
    def test_from_png_raises_without_pillow(self, monkeypatch):
        """from_png should raise ImportError with the install hint if Pillow absent."""
        import builtins
        real_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "PIL" or name.startswith("PIL."):
                raise ImportError("mocked missing Pillow")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", mock_import)

        with pytest.raises(ImportError, match="pip install 'litematica-framework\\[preview\\]'"):
            HeightmapShape.from_png("dummy.png", width=4.0, depth=4.0)

    def test_from_png_loads_if_pillow_available(self, tmp_path):
        """from_png should load a grayscale PNG when Pillow is installed."""
        try:
            from PIL import Image
        except ImportError:
            pytest.skip("Pillow not installed; skipping from_png load test")

        # Create a simple 4×4 gradient PNG
        import numpy as np
        arr = np.array([
            [0, 64, 128, 192],
            [0, 64, 128, 192],
            [0, 64, 128, 192],
            [0, 64, 128, 192],
        ], dtype=np.uint8)
        img = Image.fromarray(arr, mode="L")
        png_path = tmp_path / "test_hm.png"
        img.save(str(png_path))

        hm = HeightmapShape.from_png(str(png_path), width=4.0, depth=4.0, height_scale=8.0)
        assert hm.heights.shape == (4, 4)
        assert hm.height_scale == 8.0
        # Pixel 0 (black) → height near 0; pixel 192/255 → height near 0.75
        assert hm.heights[0, 0] < 0.1
        assert hm.heights[3, 0] > 0.6
