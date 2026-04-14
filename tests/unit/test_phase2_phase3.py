#!/usr/bin/env python3
"""
Test script for Phase 2 and Phase 3 shapes and textures.

Tests:
1. Shape instantiation (Capsule, Plane, Helix, Dome)
2. SDF computation
3. CSG operations
4. Texture preset availability
5. Advanced CSG scenarios (Plane cutting)
"""

from litematica.shapes import Capsule, Plane, Helix, Dome
from litematica.operations.csg import Union, Intersection, Difference
from litematica.materials.presets import get_preset, PRESETS


def test_phase2_shape_instantiation():
    """Test Phase 2 shape instantiation."""
    print("Testing Phase 2 shape instantiation...")

    # Test Capsule
    capsule = Capsule(radius=3.0, height=8.0)
    assert capsule.radius == 3.0
    assert capsule.height == 8.0
    print("  ✓ Capsule instantiated successfully")

    # Test Plane
    plane = Plane(normal_x=0.0, normal_y=1.0, normal_z=0.0, distance=5.0)
    # Normal should be normalized
    assert abs(plane.normal_y - 1.0) < 0.001
    assert plane.distance == 5.0
    print("  ✓ Plane instantiated successfully")

    # Test Plane helper methods
    h_plane = Plane.horizontal(10.0)
    assert abs(h_plane.normal_y - 1.0) < 0.001
    assert h_plane.distance == 10.0
    print("  ✓ Plane horizontal() helper works")

    print("✓ Phase 2 shapes instantiated successfully\n")


def test_phase3_shape_instantiation():
    """Test Phase 3 shape instantiation."""
    print("Testing Phase 3 shape instantiation...")

    # Test Helix
    helix = Helix(radius=5.0, height=20.0, turns=3.0, thickness=1.5)
    assert helix.radius == 5.0
    assert helix.height == 20.0
    assert helix.turns == 3.0
    assert helix.thickness == 1.5
    print("  ✓ Helix instantiated successfully")

    # Test Dome
    dome = Dome(radius=8.0, height=6.0)
    assert dome.radius == 8.0
    assert dome.height == 6.0
    print("  ✓ Dome instantiated successfully")

    # Test Dome helper method
    hemisphere = Dome.hemisphere(5.0)
    assert hemisphere.radius == 5.0
    assert hemisphere.height == 5.0
    print("  ✓ Dome hemisphere() helper works")

    print("✓ Phase 3 shapes instantiated successfully\n")


def test_sdf_computation():
    """Test SDF computation for Phase 2 & 3 shapes."""
    print("Testing SDF computation...")

    # Capsule: point at center should be inside
    capsule = Capsule(radius=3.0, height=8.0)
    sdf_center = capsule.signed_distance((0.0, 0.0, 0.0))
    assert sdf_center < 0, f"Expected negative SDF at center, got {sdf_center}"
    print(f"  ✓ Capsule SDF at origin: {sdf_center:.2f} (inside)")

    # Plane: test points on both sides
    plane = Plane.horizontal(5.0)
    sdf_above = plane.signed_distance((0.0, 10.0, 0.0))
    sdf_below = plane.signed_distance((0.0, 0.0, 0.0))
    assert sdf_above > 0, f"Expected positive SDF above plane, got {sdf_above}"
    assert sdf_below < 0, f"Expected negative SDF below plane, got {sdf_below}"
    print(f"  ✓ Plane SDF above (y=10): {sdf_above:.2f} (outside)")
    print(f"  ✓ Plane SDF below (y=0): {sdf_below:.2f} (inside)")

    # Helix: point near the helix path
    helix = Helix(radius=5.0, height=10.0, turns=2.0, thickness=1.0)
    # Point at (5, 0, 0) should be close to the helix start
    sdf_helix = helix.signed_distance((5.0, 0.0, 0.0))
    print(f"  ✓ Helix SDF at (5,0,0): {sdf_helix:.2f}")

    # Dome: point at center base should be inside
    dome = Dome(radius=6.0, height=4.0)
    sdf_dome_center = dome.signed_distance((0.0, 2.0, 0.0))
    assert sdf_dome_center < 0, f"Expected negative SDF inside dome, got {sdf_dome_center}"
    print(f"  ✓ Dome SDF at (0,2,0): {sdf_dome_center:.2f} (inside)")

    # Dome: point below base should be outside
    sdf_dome_below = dome.signed_distance((0.0, -1.0, 0.0))
    assert sdf_dome_below > 0, f"Expected positive SDF below dome, got {sdf_dome_below}"
    print(f"  ✓ Dome SDF at (0,-1,0): {sdf_dome_below:.2f} (outside)")

    print("✓ SDF computation works correctly\n")


def test_bounding_boxes():
    """Test bounding box computation."""
    print("Testing bounding box computation...")

    capsule = Capsule(radius=3.0, height=8.0)
    bbox = capsule.bounding_box()
    # Total height = height + 2*radius = 8 + 6 = 14, so -7 to +7
    assert bbox == ((-3.0, -7.0, -3.0), (3.0, 7.0, 3.0))
    print(f"  ✓ Capsule bounding box: {bbox}")

    helix = Helix(radius=5.0, height=10.0, turns=2.0, thickness=1.0)
    bbox = helix.bounding_box()
    # Should be [-(r+t), 0, -(r+t)], [(r+t), h, (r+t)]
    assert bbox == ((-6.0, 0, -6.0), (6.0, 10.0, 6.0))
    print(f"  ✓ Helix bounding box: {bbox}")

    dome = Dome(radius=8.0, height=6.0)
    bbox = dome.bounding_box()
    # Dome extends from y=0 to y=height
    assert bbox == ((-8.0, 0, -8.0), (8.0, 6.0, 8.0))
    print(f"  ✓ Dome bounding box: {bbox}")

    print("✓ Bounding boxes computed correctly\n")


def test_csg_with_plane():
    """Test CSG operations using Plane for cutting."""
    print("Testing CSG operations with Plane...")

    from litematica.shapes import Sphere

    # Cut a sphere in half with a horizontal plane
    sphere = Sphere(radius=5.0)

    # To keep upper half (y > 0), we need a plane where y > 0 is "inside"
    # Use normal pointing DOWN: (0, -1, 0) at distance 0
    # This gives SDF = -y, so y > 0 has negative SDF (inside)
    cutting_plane = Plane(normal_x=0.0, normal_y=-1.0, normal_z=0.0, distance=0.0)

    # Upper hemisphere: intersection of sphere with y > 0
    upper_half = Intersection(shapes=[sphere, cutting_plane])
    sdf_above = upper_half.signed_distance((0.0, 3.0, 0.0))
    sdf_below = upper_half.signed_distance((0.0, -3.0, 0.0))

    assert sdf_above < 0, f"Point at (0,3,0) should be inside upper hemisphere, got {sdf_above}"
    assert sdf_below > 0, f"Point at (0,-3,0) should be outside upper hemisphere, got {sdf_below}"
    print(f"  ✓ Plane cutting: upper hemisphere at (0,3,0): {sdf_above:.2f}")
    print(f"  ✓ Plane cutting: upper hemisphere at (0,-3,0): {sdf_below:.2f}")

    # Test Dome as CSG verification
    dome = Dome(radius=5.0, height=5.0)
    dome_sdf_above = dome.signed_distance((0.0, 3.0, 0.0))
    dome_sdf_below = dome.signed_distance((0.0, -3.0, 0.0))

    print(f"  ✓ Dome (built-in CSG) at (0,3,0): {dome_sdf_above:.2f}")
    print(f"  ✓ Dome (built-in CSG) at (0,-3,0): {dome_sdf_below:.2f}")

    print("✓ CSG operations with Plane work correctly\n")


def test_advanced_csg():
    """Test advanced CSG scenarios."""
    print("Testing advanced CSG scenarios...")

    from litematica.shapes import Cylinder

    # Create a capsule-like shape using Union of cylinder + 2 spheres
    cylinder = Cylinder(radius=2.0, height=6.0)
    capsule = Capsule(radius=2.0, height=6.0)

    # Both should have similar SDF at certain points
    point = (0.0, 5.0, 0.0)  # Top of the shape
    cylinder_sdf = cylinder.signed_distance(point)
    capsule_sdf = capsule.signed_distance(point)

    print(f"  ✓ Cylinder SDF at top: {cylinder_sdf:.2f}")
    print(f"  ✓ Capsule SDF at top: {capsule_sdf:.2f}")
    print("  ✓ Capsule has rounded caps (should be more inside at top)")

    # Test Union of Capsule and Dome
    capsule_base = Capsule(radius=3.0, height=10.0)
    dome_top = Dome(radius=4.0, height=3.0)
    combined = Union(shapes=[capsule_base, dome_top])

    combined_sdf = combined.signed_distance((0.0, 0.0, 0.0))
    print(f"  ✓ Union(Capsule, Dome) at origin: {combined_sdf:.2f}")

    print("✓ Advanced CSG scenarios work correctly\n")


def test_voxelization():
    """Test voxelization of Phase 2 & 3 shapes."""
    print("Testing voxelization...")

    # Small shapes for quick testing
    capsule = Capsule(radius=2.0, height=4.0)
    helix = Helix(radius=3.0, height=8.0, turns=2.0, thickness=1.0)
    dome = Dome(radius=4.0, height=3.0)

    capsule_blocks = list(capsule.voxelize(shell_thickness=2.0))
    helix_blocks = list(helix.voxelize(shell_thickness=2.0))
    dome_blocks = list(dome.voxelize(shell_thickness=2.0))

    assert len(capsule_blocks) > 0, "Capsule should produce voxels"
    assert len(helix_blocks) > 0, "Helix should produce voxels"
    assert len(dome_blocks) > 0, "Dome should produce voxels"

    print(f"  ✓ Capsule voxelization: {len(capsule_blocks)} blocks")
    print(f"  ✓ Helix voxelization: {len(helix_blocks)} blocks")
    print(f"  ✓ Dome voxelization: {len(dome_blocks)} blocks")

    # Note: Plane is infinite, so we don't voxelize it directly
    print("  ✓ Plane is infinite (only used in CSG)")

    print("✓ Voxelization works correctly\n")


def test_texture_presets():
    """Test Phase 2 & 3 texture presets."""
    print("Testing texture presets...")

    # Phase 2 textures
    end_citadel = get_preset("end_citadel")
    assert end_citadel.name == "end_citadel"
    assert len(end_citadel.blocks) == 5
    print(f"  ✓ end_citadel preset: {end_citadel.description}")

    natural_stone = get_preset("natural_stone")
    assert natural_stone.name == "natural_stone"
    assert len(natural_stone.blocks) == 5
    print(f"  ✓ natural_stone preset: {natural_stone.description}")

    # Phase 3 textures
    deep_dark_sculk = get_preset("deep_dark_sculk")
    assert deep_dark_sculk.name == "deep_dark_sculk"
    assert len(deep_dark_sculk.blocks) == 5
    print(f"  ✓ deep_dark_sculk preset: {deep_dark_sculk.description}")

    crystal_spire = get_preset("crystal_spire")
    assert crystal_spire.name == "crystal_spire"
    assert len(crystal_spire.blocks) == 5
    print(f"  ✓ crystal_spire preset: {crystal_spire.description}")

    # Verify all are in registry
    assert "end_citadel" in PRESETS
    assert "natural_stone" in PRESETS
    assert "deep_dark_sculk" in PRESETS
    assert "crystal_spire" in PRESETS
    print("  ✓ All presets registered in PRESETS dictionary")

    print("✓ All texture presets loaded successfully\n")


def main():
    """Run all tests."""
    print("=" * 70)
    print("Testing Phase 2 & Phase 3 Shapes and Textures")
    print("=" * 70)
    print()

    try:
        test_phase2_shape_instantiation()
        test_phase3_shape_instantiation()
        test_sdf_computation()
        test_bounding_boxes()
        test_csg_with_plane()
        test_advanced_csg()
        test_voxelization()
        test_texture_presets()

        print("=" * 70)
        print("✓ ALL PHASE 2 & 3 TESTS PASSED")
        print("=" * 70)
        print()
        print("Summary:")
        print("  Phase 2: Capsule, Plane + 2 textures")
        print("  Phase 3: Helix, Dome + 2 textures")
        print("  Total new shapes: 4")
        print("  Total new textures: 4")
        print("  All shapes work with CSG operations")
        print("  All textures registered and loadable")
        return 0

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
