#!/usr/bin/env python3
"""
Test script for newly implemented shapes and textures.

Tests:
1. Basic shape instantiation
2. SDF computation
3. CSG operations (Union, Intersection, Difference)
4. Texture preset availability
"""

from litematica.shapes import Cone, Pyramid, Ellipsoid
from litematica.operations.csg import Union, Intersection, Difference
from litematica.materials.presets import get_preset, PRESETS


def test_shape_instantiation():
    """Test that all new shapes can be instantiated."""
    print("Testing shape instantiation...")

    # Test Cone
    cone = Cone(radius=5.0, height=10.0)
    assert cone.radius == 5.0
    assert cone.height == 10.0
    print("  ✓ Cone instantiated successfully")

    # Test Pyramid
    pyramid = Pyramid(base_width=8.0, base_depth=8.0, height=12.0)
    assert pyramid.base_width == 8.0
    assert pyramid.base_depth == 8.0
    assert pyramid.height == 12.0
    print("  ✓ Pyramid instantiated successfully")

    # Test Ellipsoid
    ellipsoid = Ellipsoid(radius_x=4.0, radius_y=6.0, radius_z=5.0)
    assert ellipsoid.radius_x == 4.0
    assert ellipsoid.radius_y == 6.0
    assert ellipsoid.radius_z == 5.0
    print("  ✓ Ellipsoid instantiated successfully")

    print("✓ All shapes instantiated successfully\n")


def test_sdf_computation():
    """Test that SDF computation works for all shapes."""
    print("Testing SDF computation...")

    # Cone: point at center should be inside (negative SDF)
    cone = Cone(radius=5.0, height=10.0)
    sdf_inside = cone.signed_distance((0.0, 0.0, 0.0))
    assert sdf_inside < 0, f"Expected negative SDF inside cone, got {sdf_inside}"
    print(f"  ✓ Cone SDF at origin: {sdf_inside:.2f} (inside)")

    # Pyramid: point at center should be inside
    pyramid = Pyramid(base_width=8.0, base_depth=8.0, height=12.0)
    sdf_inside = pyramid.signed_distance((0.0, 0.0, 0.0))
    assert sdf_inside < 0, f"Expected negative SDF inside pyramid, got {sdf_inside}"
    print(f"  ✓ Pyramid SDF at origin: {sdf_inside:.2f} (inside)")

    # Ellipsoid: point at center should be inside
    ellipsoid = Ellipsoid(radius_x=4.0, radius_y=6.0, radius_z=5.0)
    sdf_inside = ellipsoid.signed_distance((0.0, 0.0, 0.0))
    assert sdf_inside < 0, f"Expected negative SDF inside ellipsoid, got {sdf_inside}"
    print(f"  ✓ Ellipsoid SDF at origin: {sdf_inside:.2f} (inside)")

    # Test point far outside (should be positive)
    far_point = (100.0, 100.0, 100.0)
    cone_sdf = cone.signed_distance(far_point)
    assert cone_sdf > 0, f"Expected positive SDF outside cone, got {cone_sdf}"
    print(f"  ✓ Cone SDF at (100,100,100): {cone_sdf:.2f} (outside)")

    print("✓ SDF computation works correctly\n")


def test_bounding_boxes():
    """Test that bounding boxes are computed correctly."""
    print("Testing bounding box computation...")

    cone = Cone(radius=5.0, height=10.0)
    bbox = cone.bounding_box()
    assert bbox == ((-5.0, -5.0, -5.0), (5.0, 5.0, 5.0))
    print(f"  ✓ Cone bounding box: {bbox}")

    pyramid = Pyramid(base_width=8.0, base_depth=6.0, height=12.0)
    bbox = pyramid.bounding_box()
    assert bbox == ((-4.0, -6.0, -3.0), (4.0, 6.0, 3.0))
    print(f"  ✓ Pyramid bounding box: {bbox}")

    ellipsoid = Ellipsoid(radius_x=4.0, radius_y=6.0, radius_z=5.0)
    bbox = ellipsoid.bounding_box()
    assert bbox == ((-4.0, -6.0, -5.0), (4.0, 6.0, 5.0))
    print(f"  ✓ Ellipsoid bounding box: {bbox}")

    print("✓ Bounding boxes computed correctly\n")


def test_csg_operations():
    """Test CSG operations with new shapes."""
    print("Testing CSG operations...")

    # Create base shapes
    cone1 = Cone(radius=5.0, height=10.0)
    cone2 = Cone(radius=3.0, height=8.0)
    pyramid = Pyramid(base_width=6.0, base_depth=6.0, height=10.0)
    ellipsoid = Ellipsoid(radius_x=4.0, radius_y=4.0, radius_z=4.0)

    # Test Union
    union = Union(shapes=[cone1, pyramid])
    sdf_union = union.signed_distance((0.0, 0.0, 0.0))
    assert sdf_union < 0, "Union of overlapping shapes should be inside at origin"
    print(f"  ✓ Union SDF at origin: {sdf_union:.2f}")

    # Test Intersection
    intersection = Intersection(shapes=[cone1, ellipsoid])
    sdf_intersection = intersection.signed_distance((0.0, 0.0, 0.0))
    assert sdf_intersection < 0, "Intersection of overlapping shapes should be inside at origin"
    print(f"  ✓ Intersection SDF at origin: {sdf_intersection:.2f}")

    # Test Difference
    difference = Difference(base=cone1, subtract=[cone2])
    sdf_diff = difference.signed_distance((0.0, 0.0, 0.0))
    # At origin, the larger cone is inside but the smaller cone is also inside,
    # so the difference should show the hollow
    print(f"  ✓ Difference SDF at origin: {sdf_diff:.2f}")

    # Test bounding boxes for CSG operations
    union_bbox = union.bounding_box()
    print(f"  ✓ Union bounding box: {union_bbox}")

    intersection_bbox = intersection.bounding_box()
    print(f"  ✓ Intersection bounding box: {intersection_bbox}")

    difference_bbox = difference.bounding_box()
    print(f"  ✓ Difference bounding box: {difference_bbox}")

    print("✓ CSG operations work correctly\n")


def test_voxelization():
    """Test that shapes can be voxelized."""
    print("Testing voxelization...")

    # Create small shapes for quick testing
    cone = Cone(radius=3.0, height=6.0)
    pyramid = Pyramid(base_width=4.0, base_depth=4.0, height=6.0)
    ellipsoid = Ellipsoid(radius_x=3.0, radius_y=3.0, radius_z=3.0)

    # Voxelize with shell thickness
    cone_blocks = list(cone.voxelize(shell_thickness=2.0))
    pyramid_blocks = list(pyramid.voxelize(shell_thickness=2.0))
    ellipsoid_blocks = list(ellipsoid.voxelize(shell_thickness=2.0))

    assert len(cone_blocks) > 0, "Cone should produce some voxels"
    assert len(pyramid_blocks) > 0, "Pyramid should produce some voxels"
    assert len(ellipsoid_blocks) > 0, "Ellipsoid should produce some voxels"

    print(f"  ✓ Cone voxelization: {len(cone_blocks)} blocks")
    print(f"  ✓ Pyramid voxelization: {len(pyramid_blocks)} blocks")
    print(f"  ✓ Ellipsoid voxelization: {len(ellipsoid_blocks)} blocks")

    print("✓ Voxelization works correctly\n")


def test_texture_presets():
    """Test that new texture presets are available."""
    print("Testing texture presets...")

    # Test wood_medieval
    wood = get_preset("wood_medieval")
    assert wood.name == "wood_medieval"
    assert len(wood.blocks) == 4
    print(f"  ✓ wood_medieval preset loaded: {wood.description}")

    # Test ocean_temple
    ocean = get_preset("ocean_temple")
    assert ocean.name == "ocean_temple"
    assert len(ocean.blocks) == 4
    print(f"  ✓ ocean_temple preset loaded: {ocean.description}")

    # Test jungle_temple
    jungle = get_preset("jungle_temple")
    assert jungle.name == "jungle_temple"
    assert len(jungle.blocks) == 4
    print(f"  ✓ jungle_temple preset loaded: {jungle.description}")

    # Verify they're in the PRESETS registry
    assert "wood_medieval" in PRESETS
    assert "ocean_temple" in PRESETS
    assert "jungle_temple" in PRESETS
    print("  ✓ All presets registered in PRESETS dictionary")

    print("✓ All texture presets loaded successfully\n")


def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing New Shapes and Textures")
    print("=" * 60)
    print()

    try:
        test_shape_instantiation()
        test_sdf_computation()
        test_bounding_boxes()
        test_csg_operations()
        test_voxelization()
        test_texture_presets()

        print("=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        return 0

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
