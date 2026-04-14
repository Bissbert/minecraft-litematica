"""
Unit tests for surface_normal and surface_normal_batch.
"""

import numpy as np
import pytest

from litematica.shapes.sphere import Sphere
from litematica.core.component import ShapeComponent, BuildContext
from litematica.core.material import SingleBlockMaterial
from litematica.core.transform import Transform


def test_sphere_top_normal():
    """For a Sphere(radius=10), the voxel nearest (0, 10, 0) should have normal ≈ (0, 1, 0)."""
    sphere = Sphere(radius=10.0)

    # The voxel at (0, 10, 0) is on the top of the sphere
    normal = sphere.surface_normal((0.0, 10.0, 0.0), eps=0.5)

    # Expected: (0, 1, 0) — pointing straight up
    tol = 0.2
    assert abs(normal[0]) < tol, f"nx={normal[0]:.4f}, expected ≈ 0"
    assert abs(normal[1] - 1.0) < tol, f"ny={normal[1]:.4f}, expected ≈ 1"
    assert abs(normal[2]) < tol, f"nz={normal[2]:.4f}, expected ≈ 0"


def test_sphere_normal_is_unit_length():
    """Surface normals from surface_normal must be unit vectors."""
    sphere = Sphere(radius=10.0)

    # Test at several surface-adjacent points
    test_points = [
        (0.0, 10.0, 0.0),
        (10.0, 0.0, 0.0),
        (0.0, 0.0, 10.0),
        (7.0, 7.0, 0.0),
    ]
    for pt in test_points:
        n = sphere.surface_normal(pt, eps=0.5)
        length = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5
        assert abs(length - 1.0) < 1e-6, f"Normal at {pt} has length {length:.6f}"


def test_surface_normal_batch_shape():
    """surface_normal_batch returns (N, 3) array for N input points."""
    sphere = Sphere(radius=10.0)
    pts = np.array([[0.0, 10.0, 0.0], [10.0, 0.0, 0.0], [0.0, 0.0, 10.0]])

    normals = sphere.surface_normal_batch(pts, eps=0.5)
    assert normals.shape == (3, 3), f"Expected (3, 3), got {normals.shape}"

    # Norms should all be ~1
    lengths = np.linalg.norm(normals, axis=1)
    np.testing.assert_allclose(lengths, 1.0, atol=1e-6)


def test_surface_normal_batch_top_sphere():
    """Batch normals at the top of a sphere should point up."""
    sphere = Sphere(radius=10.0)
    pts = np.array([[0.0, 10.0, 0.0]])

    normals = sphere.surface_normal_batch(pts, eps=0.5)

    tol = 0.2
    assert abs(normals[0, 0]) < tol, f"nx={normals[0,0]:.4f}"
    assert abs(normals[0, 1] - 1.0) < tol, f"ny={normals[0,1]:.4f}"
    assert abs(normals[0, 2]) < tol, f"nz={normals[0,2]:.4f}"


def test_pass_normals_populates_ctx():
    """ShapeComponent with pass_normals=True must fill ctx.normals."""
    sphere = Sphere(radius=5.0)
    material = SingleBlockMaterial(block_id="minecraft:stone")
    component = ShapeComponent(
        shape=sphere,
        material=material,
        transform=Transform.identity(),
        shell_thickness=1.0,  # shell so we have surface voxels
        pass_normals=True,
    )

    ctx = BuildContext()
    component.build(ctx)

    # Some normals must have been stored
    assert len(ctx.normals) > 0, "ctx.normals is empty with pass_normals=True"

    # Check that all stored normals are (approximately) unit length
    for pos, normal in ctx.normals.items():
        length = (normal[0] ** 2 + normal[1] ** 2 + normal[2] ** 2) ** 0.5
        assert abs(length - 1.0) < 0.01, (
            f"Normal at {pos} has length {length:.4f}, expected ~1.0"
        )


def test_pass_normals_false_leaves_ctx_empty():
    """ShapeComponent with pass_normals=False (default) must leave ctx.normals empty."""
    sphere = Sphere(radius=5.0)
    material = SingleBlockMaterial(block_id="minecraft:stone")
    component = ShapeComponent(
        shape=sphere,
        material=material,
        transform=Transform.identity(),
        shell_thickness=0.0,
        pass_normals=False,
    )

    ctx = BuildContext()
    component.build(ctx)

    assert len(ctx.normals) == 0, "ctx.normals should be empty when pass_normals=False"
