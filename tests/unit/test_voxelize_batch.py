"""
Unit tests: signed_distance_batch matches the scalar signed_distance for
all 10 vectorized shape classes.
"""

import numpy as np
import pytest

from litematica.shapes.sphere import Sphere
from litematica.shapes.box import Box
from litematica.shapes.cylinder import Cylinder
from litematica.shapes.ellipsoid import Ellipsoid
from litematica.shapes.cone import Cone
from litematica.shapes.capsule import Capsule
from litematica.shapes.torus import Torus
from litematica.shapes.pyramid import Pyramid
from litematica.shapes.plane import Plane
from litematica.shapes.dome import Dome


RNG = np.random.default_rng(42)


def random_points(n: int = 200, scale: float = 15.0) -> np.ndarray:
    """Return an (n, 3) float64 array of random points."""
    return (RNG.random((n, 3)) - 0.5) * 2 * scale


def scalar_batch(shape, points: np.ndarray) -> np.ndarray:
    """Reference: loop scalar signed_distance over the point array."""
    return np.array([shape.signed_distance(tuple(p)) for p in points])


SHAPES = [
    ("Sphere",     Sphere(radius=8.0)),
    ("Box",        Box(width=10.0, height=6.0, depth=4.0)),
    ("Cylinder",   Cylinder(radius=5.0, height=12.0)),
    ("Ellipsoid",  Ellipsoid(radius_x=8.0, radius_y=5.0, radius_z=3.0)),
    ("Cone",       Cone(radius=6.0, height=10.0)),
    ("Capsule",    Capsule(radius=3.0, height=8.0)),
    ("Torus",      Torus(major_radius=8.0, minor_radius=3.0)),
    ("Pyramid",    Pyramid(base_width=10.0, base_depth=8.0, height=12.0)),
    ("Plane",      Plane(normal_x=0.0, normal_y=1.0, normal_z=0.0, distance=2.0)),
    ("Dome",       Dome(radius=8.0, height=6.0)),
]


@pytest.mark.parametrize("name,shape", SHAPES, ids=[s[0] for s in SHAPES])
def test_batch_matches_scalar(name, shape):
    """signed_distance_batch must agree with signed_distance within tolerance."""
    pts = random_points(200, scale=15.0)

    vectorized = shape.signed_distance_batch(pts)
    reference = scalar_batch(shape, pts)

    assert vectorized.shape == (200,), f"{name}: wrong output shape {vectorized.shape}"
    np.testing.assert_allclose(
        vectorized,
        reference,
        rtol=1e-5,
        atol=1e-6,
        err_msg=f"{name}: signed_distance_batch disagrees with scalar signed_distance",
    )
