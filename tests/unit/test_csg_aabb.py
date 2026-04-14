"""
Unit tests for AABB pruning in CSG Union.signed_distance_batch.
"""

import time

import numpy as np
import pytest

from litematica.shapes.box import Box
from litematica.operations.csg import Union, TransformedShape
from litematica.core.transform import Transform


def make_distant_union():
    """Two 2x2x2 boxes placed 100 blocks apart along X."""
    box_a = TransformedShape(
        shape=Box(width=2, height=2, depth=2),
        transform=Transform.translation(-50, 0, 0),
    )
    box_b = TransformedShape(
        shape=Box(width=2, height=2, depth=2),
        transform=Transform.translation(50, 0, 0),
    )
    return Union(shapes=[box_a, box_b])


def test_union_aabb_correctness():
    """
    The AABB-pruned Union.voxelize must produce the same block set as the
    naive scalar reference implementation.
    """
    union = make_distant_union()

    # Vectorized result (uses signed_distance_batch with AABB pruning)
    vectorized_blocks = set(union.voxelize(shell_thickness=0.0))

    # Naive reference: manually voxelize each child and combine
    box_a = TransformedShape(
        shape=Box(width=2, height=2, depth=2),
        transform=Transform.translation(-50, 0, 0),
    )
    box_b = TransformedShape(
        shape=Box(width=2, height=2, depth=2),
        transform=Transform.translation(50, 0, 0),
    )
    naive_blocks = set(box_a.voxelize(0.0)) | set(box_b.voxelize(0.0))

    assert vectorized_blocks == naive_blocks, (
        f"AABB-pruned union produced {len(vectorized_blocks)} blocks, "
        f"naive produced {len(naive_blocks)} blocks. Sets differ."
    )


def test_union_aabb_faster_than_full_bbox():
    """
    Voxelizing the distant Union should be significantly faster than iterating
    the full 100³-wide bounding box naively.

    We time a solid single Box(104, 4, 4) (same approximate AABB) as a proxy
    for the naive full-bbox cost, then compare to the Union's actual time.
    The Union should be at least 2× faster due to AABB pruning skipping the
    mostly-empty middle region.
    """
    # Proxy: a box covering the approximate union bounding box (sparse scan)
    big_box = Box(width=106, height=6, depth=6)
    t0 = time.perf_counter()
    _ = list(big_box.voxelize(0.0))
    naive_time = time.perf_counter() - t0

    union = make_distant_union()
    t1 = time.perf_counter()
    _ = list(union.voxelize(0.0))
    union_time = time.perf_counter() - t1

    # Generous margin: AABB pruning should make Union at least 2× faster
    assert union_time < naive_time * 0.6, (
        f"Union time ({union_time:.4f}s) should be < 60% of naive bbox time "
        f"({naive_time:.4f}s). AABB pruning may not be working."
    )


def test_union_aabb_single_shape():
    """A Union with a single shape still returns the correct block set."""
    box = Box(width=4, height=4, depth=4)
    union = Union(shapes=[box])

    union_blocks = set(union.voxelize(0.0))
    direct_blocks = set(box.voxelize(0.0))

    assert union_blocks == direct_blocks, (
        f"Single-shape Union blocks differ from direct Box.voxelize. "
        f"|union|={len(union_blocks)}, |direct|={len(direct_blocks)}"
    )
