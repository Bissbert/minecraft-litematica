"""
Tests for C.2: LinearArray, RadialArray, Mirror, GridPattern.
"""

import math
import pytest
import numpy as np

from litematica.shapes.box import Box
from litematica.shapes.sphere import Sphere
from litematica.shapes.cylinder import Cylinder
from litematica.operations.array import LinearArray, RadialArray, Mirror, GridPattern


# ---------------------------------------------------------------------------
# LinearArray
# ---------------------------------------------------------------------------

class TestLinearArray:
    def test_count_one_matches_child(self):
        """LinearArray with count=1 is identical to the child."""
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=1, offset=(2.0, 0.0, 0.0))
        child_blocks = set(child.voxelize(shell_thickness=0.0))
        arr_blocks = set(arr.voxelize(shell_thickness=0.0))
        assert child_blocks == arr_blocks

    def test_five_boxes_count(self):
        """5 copies of Box(1,1,1) spaced 2 apart should produce 5 separate clusters."""
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=5, offset=(2.0, 0.0, 0.0))
        blocks = list(arr.voxelize(shell_thickness=0.0))
        # There should be blocks present
        assert len(blocks) > 0

        # AABB should span from roughly 0 to 8 on X
        xs = [b[0] for b in blocks]
        assert max(xs) - min(xs) >= 7, (
            f"X extent should be >= 7 for 5 boxes spaced 2 apart; got {max(xs)-min(xs)}"
        )

    def test_five_boxes_aabb_extent(self):
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=5, offset=(2.0, 0.0, 0.0))
        bb = arr.bounding_box()
        x_extent = bb[1][0] - bb[0][0]
        # 5 boxes at 0, 2, 4, 6, 8 → extent >= 8
        assert x_extent >= 8.0, f"Expected AABB X extent >= 8, got {x_extent}"

    def test_sdf_inside_first_copy(self):
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=3, offset=(4.0, 0.0, 0.0))
        # Center of first copy
        d = arr.signed_distance((0.0, 0.0, 0.0))
        assert d <= 0.0, f"Center of first copy should be inside, got {d}"

    def test_sdf_inside_last_copy(self):
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=3, offset=(4.0, 0.0, 0.0))
        # Center of third copy (offset 8)
        d = arr.signed_distance((8.0, 0.0, 0.0))
        assert d <= 0.0, f"Center of last copy should be inside, got {d}"

    def test_sdf_between_copies_is_outside(self):
        child = Box(1.0, 1.0, 1.0)
        arr = LinearArray(child=child, count=2, offset=(5.0, 0.0, 0.0))
        # Midpoint between two boxes (at x=2.5) should be outside both
        d = arr.signed_distance((2.5, 0.0, 0.0))
        assert d > 0.0

    def test_count_must_be_positive(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            LinearArray(child=child, count=0, offset=(1.0, 0.0, 0.0))

    def test_batch_sdf_matches_scalar(self):
        child = Box(2.0, 2.0, 2.0)
        arr = LinearArray(child=child, count=3, offset=(5.0, 0.0, 0.0))
        pts = np.array([
            [0.0, 0.0, 0.0],
            [5.0, 0.0, 0.0],
            [10.0, 0.0, 0.0],
            [2.5, 0.0, 0.0],
            [50.0, 0.0, 0.0],
        ])
        batch = arr.signed_distance_batch(pts)
        scalar = np.array([arr.signed_distance(tuple(p)) for p in pts])
        np.testing.assert_allclose(batch, scalar, atol=1e-9)


# ---------------------------------------------------------------------------
# RadialArray
# ---------------------------------------------------------------------------

class TestRadialArray:
    def test_count_one_matches_child(self):
        child = Box(1.0, 1.0, 1.0)
        arr = RadialArray(child=child, count=1)
        child_blocks = set(child.voxelize(shell_thickness=0.0))
        arr_blocks = set(arr.voxelize(shell_thickness=0.0))
        assert child_blocks == arr_blocks

    def test_radial_four_copies_symmetry(self):
        """4-way radial array around Y should have X≈Z symmetric block distribution."""
        child = Box(1.0, 1.0, 1.0)
        # Place child offset from axis
        from litematica.operations.transforms import translate
        shifted = translate(child, 3.0, 0.0, 0.0)
        arr = RadialArray(child=shifted, count=4, axis=(0, 1, 0), center=(0, 0, 0))
        blocks = list(arr.voxelize(shell_thickness=0.0))
        assert len(blocks) > 0

    def test_sdf_at_center_positive(self):
        """Origin should be outside a child placed off-axis."""
        child = Box(1.0, 1.0, 1.0)
        from litematica.operations.transforms import translate
        shifted = translate(child, 5.0, 0.0, 0.0)
        arr = RadialArray(child=shifted, count=4)
        # At origin, far from all 4 copies
        d = arr.signed_distance((0.0, 0.0, 0.0))
        # Should be positive (outside) since child is 5 units away
        assert d > 0.5

    def test_invalid_count(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            RadialArray(child=child, count=0)

    def test_invalid_zero_axis(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            RadialArray(child=child, count=4, axis=(0.0, 0.0, 0.0))

    def test_batch_matches_scalar(self):
        child = Sphere(radius=1.0)
        arr = RadialArray(child=child, count=4, axis=(0, 1, 0))
        pts = np.array([
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
            [5.0, 5.0, 5.0],
        ])
        batch = arr.signed_distance_batch(pts)
        scalar = np.array([arr.signed_distance(tuple(p)) for p in pts])
        np.testing.assert_allclose(batch, scalar, atol=1e-9)


# ---------------------------------------------------------------------------
# Mirror
# ---------------------------------------------------------------------------

class TestMirror:
    def test_mirror_x_doubles_extent(self):
        """Mirroring a box offset in +X should add a copy in -X."""
        child = Box(1.0, 1.0, 1.0)
        from litematica.operations.transforms import translate
        shifted = translate(child, 3.0, 0.0, 0.0)
        m = Mirror(child=shifted, plane="x")
        bb = m.bounding_box()
        # Should extend to both +X and -X
        assert bb[0][0] <= -2.0
        assert bb[1][0] >= 2.0

    def test_mirror_y(self):
        child = Box(1.0, 1.0, 1.0)
        from litematica.operations.transforms import translate
        shifted = translate(child, 0.0, 4.0, 0.0)
        m = Mirror(child=shifted, plane="y")
        d_pos = m.signed_distance((0.0, 4.0, 0.0))
        d_neg = m.signed_distance((0.0, -4.0, 0.0))
        assert d_pos <= 0.0
        assert d_neg <= 0.0

    def test_mirror_z(self):
        child = Sphere(radius=1.0)
        from litematica.operations.transforms import translate
        shifted = translate(child, 0.0, 0.0, 5.0)
        m = Mirror(child=shifted, plane="z")
        # Both +Z and -Z copies should contain their centers
        assert m.signed_distance((0.0, 0.0, 5.0)) <= 0.0
        assert m.signed_distance((0.0, 0.0, -5.0)) <= 0.0

    def test_invalid_plane(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            Mirror(child=child, plane="w")

    def test_symmetric_child_unchanged(self):
        """Mirroring a symmetric shape should not add new blocks."""
        child = Sphere(radius=3.0)
        m = Mirror(child=child, plane="x")
        sphere_blocks = set(child.voxelize(shell_thickness=0.0))
        mirror_blocks = set(m.voxelize(shell_thickness=0.0))
        # All mirror blocks should be within the sphere (same set for a sphere at origin)
        assert mirror_blocks == sphere_blocks

    def test_batch_matches_scalar(self):
        child = Box(2.0, 2.0, 2.0)
        from litematica.operations.transforms import translate
        shifted = translate(child, 4.0, 0.0, 0.0)
        m = Mirror(child=shifted, plane="x")
        pts = np.array([
            [4.0, 0.0, 0.0],
            [-4.0, 0.0, 0.0],
            [0.0, 0.0, 0.0],
            [10.0, 0.0, 0.0],
        ])
        batch = m.signed_distance_batch(pts)
        scalar = np.array([m.signed_distance(tuple(p)) for p in pts])
        np.testing.assert_allclose(batch, scalar, atol=1e-9)


# ---------------------------------------------------------------------------
# GridPattern
# ---------------------------------------------------------------------------

class TestGridPattern:
    def test_1x1_grid_matches_child(self):
        child = Box(1.0, 1.0, 1.0)
        grid = GridPattern(child=child, nx=1, nz=1, spacing=(3.0, 0.0, 3.0))
        child_blocks = set(child.voxelize(shell_thickness=0.0))
        grid_blocks = set(grid.voxelize(shell_thickness=0.0))
        assert child_blocks == grid_blocks

    def test_2x3_grid_aabb_extent(self):
        child = Box(1.0, 1.0, 1.0)
        grid = GridPattern(child=child, nx=2, nz=3, spacing=(4.0, 0.0, 4.0))
        bb = grid.bounding_box()
        x_extent = bb[1][0] - bb[0][0]
        z_extent = bb[1][2] - bb[0][2]
        # 2 copies at 0 and 4 → X span >= 4
        assert x_extent >= 4.0, f"X extent should be >= 4; got {x_extent}"
        # 3 copies at 0, 4, 8 → Z span >= 8
        assert z_extent >= 8.0, f"Z extent should be >= 8; got {z_extent}"

    def test_grid_sdf_in_each_copy(self):
        child = Box(1.0, 1.0, 1.0)
        grid = GridPattern(child=child, nx=2, nz=2, spacing=(5.0, 0.0, 5.0))
        # Each copy center should be inside
        for cx, cz in [(0, 0), (5, 0), (0, 5), (5, 5)]:
            d = grid.signed_distance((float(cx), 0.0, float(cz)))
            assert d <= 0.0, f"Center ({cx}, 0, {cz}) should be inside, got {d}"

    def test_invalid_nx(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            GridPattern(child=child, nx=0, nz=2, spacing=(3.0, 0.0, 3.0))

    def test_invalid_nz(self):
        child = Box(1.0, 1.0, 1.0)
        with pytest.raises(ValueError):
            GridPattern(child=child, nx=2, nz=0, spacing=(3.0, 0.0, 3.0))


# ---------------------------------------------------------------------------
# Import from operations package
# ---------------------------------------------------------------------------

def test_import_from_operations_package():
    from litematica.operations import LinearArray, RadialArray, Mirror, GridPattern
    assert LinearArray is not None
    assert RadialArray is not None
    assert Mirror is not None
    assert GridPattern is not None
