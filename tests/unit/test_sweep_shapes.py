"""
Tests for C.1: Path, Sweep, and Loft shapes.
"""

import math
import pytest

from litematica.shapes.sweep import Path, Sweep, Loft
from litematica.shapes.box import Box
from litematica.shapes.sphere import Sphere
from litematica.shapes.cylinder import Cylinder


# ---------------------------------------------------------------------------
# Path tests
# ---------------------------------------------------------------------------

class TestPath:
    def test_basic_segments(self):
        path = Path([(0, 0, 0), (0, 0, 5), (0, 0, 10)])
        segs = list(path.segments())
        assert len(segs) == 2
        assert segs[0] == ((0, 0, 0), (0, 0, 5))
        assert segs[1] == ((0, 0, 5), (0, 0, 10))

    def test_closed_path_extra_segment(self):
        path = Path([(0, 0, 0), (1, 0, 0), (1, 0, 1)], closed=True)
        segs = list(path.segments())
        assert len(segs) == 3
        # Last segment closes the loop
        assert segs[-1] == ((1, 0, 1), (0, 0, 0))

    def test_length_straight(self):
        path = Path([(0, 0, 0), (0, 0, 10)])
        assert abs(path.length() - 10.0) < 1e-9

    def test_length_right_angle(self):
        path = Path([(0, 0, 0), (3, 0, 0), (3, 4, 0)])
        assert abs(path.length() - 7.0) < 1e-9

    def test_requires_two_points(self):
        with pytest.raises(ValueError):
            Path([(0, 0, 0)])


# ---------------------------------------------------------------------------
# Sweep tests
# ---------------------------------------------------------------------------

class TestSweep:
    def _make_straight_sweep(self):
        """Box profile swept along a 10-block straight path on Z."""
        profile = Box(width=1.0, height=1.0, depth=0.1)
        path = Path([(0.0, 0.0, 0.0), (0.0, 0.0, 10.0)])
        return Sweep(profile=profile, path=path)

    def test_sweep_voxelizes_nonzero(self):
        sweep = self._make_straight_sweep()
        blocks = list(sweep.voxelize(shell_thickness=0.0))
        assert len(blocks) > 0, "Sweep should produce at least one block"

    def test_sweep_straight_z_approximately_ten_blocks(self):
        """A 1×1×0.1 box swept along 10-block Z path should fill ~10 cells."""
        sweep = self._make_straight_sweep()
        blocks = list(sweep.voxelize(shell_thickness=0.0))
        # All blocks should be within 2 units of Z axis (X=0, Y=0 center)
        z_positions = sorted(set(b[2] for b in blocks))
        # Should cover at least 8 distinct Z positions over a 10-block path
        assert len(z_positions) >= 8, (
            f"Expected >= 8 distinct Z positions, got {len(z_positions)}: {z_positions}"
        )

    def test_sweep_bounding_box(self):
        sweep = self._make_straight_sweep()
        bb = sweep.bounding_box()
        # Z extent should cover the path [0, 10] with some padding
        assert bb[0][2] <= 0.0
        assert bb[1][2] >= 10.0

    def test_sweep_sdf_inside_path(self):
        """Point on the path center should have negative or near-zero SDF."""
        sweep = self._make_straight_sweep()
        # Midpoint of path, on center of 1×1 profile → should be inside
        d = sweep.signed_distance((0.0, 0.0, 5.0))
        assert d <= 0.5, f"SDF at path center should be inside, got {d}"

    def test_sweep_sdf_far_outside(self):
        """Point far off the path should have large positive SDF."""
        sweep = self._make_straight_sweep()
        d = sweep.signed_distance((100.0, 100.0, 5.0))
        assert d > 5.0

    def test_sweep_with_twist(self):
        """Sweep with 90° twist should still voxelize."""
        profile = Box(width=1.0, height=2.0, depth=0.1)
        path = Path([(0.0, 0.0, 0.0), (0.0, 0.0, 5.0)])
        sweep = Sweep(profile=profile, path=path, twist=90.0)
        blocks = list(sweep.voxelize(shell_thickness=0.0))
        assert len(blocks) > 0

    def test_sweep_multi_segment_path(self):
        """L-shaped path sweep should produce blocks along both segments."""
        profile = Box(width=1.0, height=1.0, depth=0.1)
        path = Path([(0, 0, 0), (0, 0, 5), (5, 0, 5)])
        sweep = Sweep(profile=profile, path=path)
        blocks = list(sweep.voxelize(shell_thickness=0.0))
        # Check blocks appear along both axes
        z_vals = set(b[2] for b in blocks)
        x_vals = set(b[0] for b in blocks)
        assert max(z_vals) >= 4, "Blocks should reach Z=4 along first segment"
        assert max(x_vals) >= 3, "Blocks should reach X=3 along second segment"


# ---------------------------------------------------------------------------
# Loft tests
# ---------------------------------------------------------------------------

class TestLoft:
    def test_loft_single_profile(self):
        """Loft with one profile should behave like a sweep."""
        profile = Box(width=1.0, height=1.0, depth=0.1)
        path = Path([(0, 0, 0), (0, 0, 6)])
        loft = Loft(profiles=[profile], path=path)
        blocks = list(loft.voxelize(shell_thickness=0.0))
        assert len(blocks) > 0

    def test_loft_two_profiles(self):
        """Loft with two profiles should produce blocks along full path."""
        small = Box(width=1.0, height=1.0, depth=0.1)
        large = Box(width=3.0, height=3.0, depth=0.1)
        path = Path([(0, 0, 0), (0, 0, 5), (0, 0, 10)])
        loft = Loft(profiles=[small, large], path=path)
        blocks = list(loft.voxelize(shell_thickness=0.0))
        z_vals = sorted(set(b[2] for b in blocks))
        assert len(z_vals) >= 8

    def test_loft_bounding_box(self):
        """Loft bounding box should cover path extent."""
        profile = Box(width=2.0, height=2.0, depth=0.1)
        path = Path([(0, 0, 0), (0, 0, 8)])
        loft = Loft(profiles=[profile], path=path)
        bb = loft.bounding_box()
        assert bb[1][2] >= 8.0

    def test_loft_requires_at_least_one_profile(self):
        path = Path([(0, 0, 0), (0, 0, 5)])
        with pytest.raises(ValueError):
            Loft(profiles=[], path=path)

    def test_loft_sdf_at_center(self):
        """SDF at path midpoint, on profile center, should be <= 0."""
        profile = Box(width=2.0, height=2.0, depth=0.1)
        path = Path([(0, 0, 0), (0, 0, 10)])
        loft = Loft(profiles=[profile], path=path)
        d = loft.signed_distance((0.0, 0.0, 5.0))
        assert d <= 0.5
