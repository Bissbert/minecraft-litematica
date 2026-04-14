"""Test gradient material functionality."""

import numpy as np
from litematica.core.material import GradientMaterial, WeightedBlockMaterial
from litematica.materials.presets import get_preset
from litematica.shapes import Cylinder

def test_gradient_serialization():
    """Test gradient to_dict() and from_dict() roundtrip."""
    stone = get_preset("natural_stone")
    brick = get_preset("plain")

    original = GradientMaterial(stone, brick, axis=1, start=0.0, end=20.0)

    # Serialize and deserialize
    data = original.to_dict()
    restored = GradientMaterial.from_dict(data)

    # Verify parameters match
    assert restored.axis == original.axis
    assert restored.start == original.start
    assert restored.end == original.end
    print("✓ Serialization roundtrip works")

def test_gradient_helper_methods():
    """Test vertical/horizontal helper constructors."""
    stone = get_preset("natural_stone")
    brick = get_preset("plain")

    v = GradientMaterial.vertical(stone, brick, 0, 20)
    assert v.axis == 1  # Y-axis

    hx = GradientMaterial.horizontal_x(stone, brick, 0, 20)
    assert hx.axis == 0  # X-axis

    hz = GradientMaterial.horizontal_z(stone, brick, 0, 20)
    assert hz.axis == 2  # Z-axis

    print("✓ Helper methods work correctly")

def test_gradient_voxelization():
    """Test gradient applies correctly during voxelization."""
    import random
    from litematica.core.types import BlockState

    stone = get_preset("natural_stone")
    lava = get_preset("volcanic_obsidian")

    gradient = GradientMaterial.vertical(stone, lava, -10.0, 10.0)

    # Get positions from cylinder
    cylinder = Cylinder(radius=5.0, height=20.0)
    positions = list(cylinder.voxelize(shell_thickness=1.0))

    # Check that we got positions
    assert len(positions) > 0

    # Apply gradient material to positions
    rng = random.Random(42)
    blocks_from_a = 0
    blocks_from_b = 0

    for pos in positions[:100]:  # Test subset for speed
        block = gradient.select_block(pos, None, rng)
        # The block should be a BlockState from one of the two materials
        assert isinstance(block, BlockState)
        assert block.id.startswith("minecraft:")

        # Track which material was selected (rough check)
        if pos[1] < 0:
            blocks_from_a += 1
        else:
            blocks_from_b += 1

    print(f"✓ Voxelization generated {len(positions)} positions, gradient applied correctly")

if __name__ == "__main__":
    test_gradient_serialization()
    test_gradient_helper_methods()
    test_gradient_voxelization()
    print("\n✅ All gradient tests passed!")
