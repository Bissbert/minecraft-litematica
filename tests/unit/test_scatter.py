"""
Tests for C.4: poisson_disk_2d and weighted_noise_3d.
"""

import math
import random
import pytest

from litematica.operations.scatter import poisson_disk_2d, weighted_noise_3d


# ---------------------------------------------------------------------------
# poisson_disk_2d
# ---------------------------------------------------------------------------

class TestPoissonDisk2D:
    def test_returns_at_least_ten_points(self):
        """20×20 region with min_distance=3 should yield >= 10 points."""
        rng = random.Random(0)
        points = list(poisson_disk_2d(20, 20, min_distance=3.0, rng=rng))
        assert len(points) >= 10, f"Expected >= 10 points, got {len(points)}"

    def test_all_points_within_bounds(self):
        rng = random.Random(42)
        points = list(poisson_disk_2d(20, 20, min_distance=3.0, rng=rng))
        for x, z in points:
            assert 0 <= x < 20, f"x={x} out of bounds [0, 20)"
            assert 0 <= z < 20, f"z={z} out of bounds [0, 20)"

    def test_minimum_distance_respected(self):
        """Every pair of returned points must be at least min_distance apart."""
        min_dist = 3.0
        rng = random.Random(7)
        points = list(poisson_disk_2d(20, 20, min_distance=min_dist, rng=rng))

        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                xi, zi = points[i]
                xj, zj = points[j]
                dist = math.sqrt((xi - xj) ** 2 + (zi - zj) ** 2)
                assert dist >= min_dist - 1e-9, (
                    f"Points {points[i]} and {points[j]} are only {dist:.3f} apart "
                    f"(min_distance={min_dist})"
                )

    def test_reproducible_with_same_seed(self):
        """Same seed should produce identical results."""
        pts1 = list(poisson_disk_2d(15, 15, min_distance=2.5, rng=random.Random(99)))
        pts2 = list(poisson_disk_2d(15, 15, min_distance=2.5, rng=random.Random(99)))
        assert pts1 == pts2

    def test_different_seeds_different_results(self):
        """Different seeds should (almost certainly) produce different layouts."""
        pts1 = list(poisson_disk_2d(15, 15, min_distance=2.5, rng=random.Random(1)))
        pts2 = list(poisson_disk_2d(15, 15, min_distance=2.5, rng=random.Random(2)))
        assert pts1 != pts2

    def test_small_region_returns_at_least_one_point(self):
        rng = random.Random(0)
        points = list(poisson_disk_2d(5, 5, min_distance=1.0, rng=rng))
        assert len(points) >= 1

    def test_invalid_min_distance_raises(self):
        with pytest.raises(ValueError):
            list(poisson_disk_2d(10, 10, min_distance=0.0, rng=random.Random(0)))

    def test_invalid_dimensions_raise(self):
        with pytest.raises(ValueError):
            list(poisson_disk_2d(0, 10, min_distance=1.0, rng=random.Random(0)))


# ---------------------------------------------------------------------------
# weighted_noise_3d
# ---------------------------------------------------------------------------

class TestWeightedNoise3D:
    def test_returns_positions_within_box(self):
        rng = random.Random(0)
        box = ((0, 0, 0), (10, 10, 10))
        points = list(weighted_noise_3d(box=box, scale=0.2, threshold=0.3, rng=rng))
        for x, y, z in points:
            assert 0 <= x <= 10
            assert 0 <= y <= 10
            assert 0 <= z <= 10

    def test_low_threshold_returns_many_points(self):
        """Threshold near 0 should return most of the box."""
        rng = random.Random(0)
        box = ((0, 0, 0), (5, 5, 5))
        points = list(weighted_noise_3d(box=box, scale=0.3, threshold=0.0, rng=rng))
        # All 6^3 = 216 positions should be returned
        assert len(points) == 216

    def test_high_threshold_returns_few_points(self):
        """Threshold at 1.0 should return almost no points."""
        rng = random.Random(0)
        box = ((0, 0, 0), (10, 10, 10))
        points = list(weighted_noise_3d(box=box, scale=0.2, threshold=1.0, rng=rng))
        assert len(points) == 0

    def test_reproducible_with_same_seed(self):
        rng1 = random.Random(55)
        rng2 = random.Random(55)
        box = ((0, 0, 0), (8, 8, 8))
        pts1 = list(weighted_noise_3d(box=box, scale=0.2, threshold=0.5, rng=rng1))
        pts2 = list(weighted_noise_3d(box=box, scale=0.2, threshold=0.5, rng=rng2))
        assert pts1 == pts2

    def test_different_seeds_differ(self):
        rng1 = random.Random(1)
        rng2 = random.Random(2)
        box = ((0, 0, 0), (8, 8, 8))
        pts1 = list(weighted_noise_3d(box=box, scale=0.2, threshold=0.5, rng=rng1))
        pts2 = list(weighted_noise_3d(box=box, scale=0.2, threshold=0.5, rng=rng2))
        assert pts1 != pts2

    def test_invalid_scale_raises(self):
        with pytest.raises(ValueError):
            list(weighted_noise_3d(
                box=((0, 0, 0), (5, 5, 5)),
                scale=0.0,
                threshold=0.5,
                rng=random.Random(0),
            ))

    def test_returns_tuples_of_ints(self):
        rng = random.Random(0)
        box = ((0, 0, 0), (4, 4, 4))
        points = list(weighted_noise_3d(box=box, scale=0.3, threshold=0.3, rng=rng))
        for p in points:
            assert isinstance(p, tuple)
            assert len(p) == 3
            assert all(isinstance(c, int) for c in p)

    def test_moderate_threshold_between_extremes(self):
        """Mid-range threshold should return between 0 and all-points count."""
        rng = random.Random(0)
        box = ((0, 0, 0), (6, 6, 6))
        pts = list(weighted_noise_3d(box=box, scale=0.15, threshold=0.5, rng=rng))
        total = 7 * 7 * 7  # 343 positions
        assert 0 < len(pts) < total, (
            f"Mid threshold should give intermediate count, got {len(pts)} / {total}"
        )
