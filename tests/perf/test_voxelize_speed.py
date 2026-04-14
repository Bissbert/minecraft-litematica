"""
Performance test: vectorized voxelization of a 100³ box.

Asserts completion in under 2 seconds on the test runner.
"""

import time

import pytest

from litematica.shapes.box import Box


def test_voxelize_100_cube_under_2s():
    """Voxelizing a 100x100x100 solid box must complete in under 2 seconds."""
    box = Box(width=100, height=100, depth=100)

    start = time.perf_counter()
    blocks = list(box.voxelize(shell_thickness=0.0))
    elapsed = time.perf_counter() - start

    # Sanity: solid 100³ box produces roughly 100³ blocks (minus pad/fudge)
    assert len(blocks) > 900_000, f"Expected ~1M blocks, got {len(blocks)}"

    assert elapsed < 2.0, (
        f"Voxelization took {elapsed:.3f}s, expected < 2.0s. "
        "The vectorized path may not be engaged."
    )
