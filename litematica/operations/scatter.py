"""
Procedural placement helpers.

These are pure utility functions — no Component or shape coupling.
Callers import them directly and use the returned iterators to place blocks.

poisson_disk_2d
---------------
Bridson's Poisson-disk sampling algorithm in the XZ plane.
Returns (x, z) integer positions with guaranteed minimum separation.

weighted_noise_3d
-----------------
Value-noise-based scatter in a 3-D box.
Returns (x, y, z) integer positions where the noise value exceeds a
threshold, optionally weighted by a simple gradient.
"""

from __future__ import annotations

import random as _random
from typing import Iterator, List, Tuple

import numpy as np

# Type aliases (mirrors litematica.core.types without importing the full package)
Vec3Int = Tuple[int, int, int]
Vec3IntBox = Tuple[Vec3Int, Vec3Int]


# ---------------------------------------------------------------------------
# Poisson-disk sampling (Bridson's algorithm)
# ---------------------------------------------------------------------------

def poisson_disk_2d(
    width: int,
    depth: int,
    min_distance: float,
    rng: _random.Random,
    k: int = 30,
) -> Iterator[Tuple[int, int]]:
    """
    Bridson's Poisson-disk sampling in a 2-D region of size [0, width) × [0, depth).

    Returns integer (x, z) positions such that every pair of returned points
    is at least ``min_distance`` apart (Euclidean).

    Args:
        width:        Width of the sampling region (X dimension).
        depth:        Depth of the sampling region (Z dimension).
        min_distance: Minimum Euclidean separation between any two points.
        rng:          ``random.Random`` instance (for reproducibility).
        k:            Candidates tried per active point (default 30).
                      Higher k → better packing, more iterations.

    Yields:
        (x, z) integer tuples.
    """
    if min_distance <= 0:
        raise ValueError("min_distance must be positive")
    if width <= 0 or depth <= 0:
        raise ValueError("width and depth must be positive")

    cell_size = min_distance / math.sqrt(2.0)

    # Background grid: cell_size spacing, value = index into samples list
    grid_w = int(math.ceil(width / cell_size)) + 1
    grid_d = int(math.ceil(depth / cell_size)) + 1
    grid: List[int | None] = [None] * (grid_w * grid_d)

    def grid_idx(x: float, z: float) -> int:
        return int(x / cell_size) + int(z / cell_size) * grid_w

    def neighbors_ok(x: float, z: float) -> bool:
        """Return True if no existing sample is closer than min_distance."""
        gx = int(x / cell_size)
        gz = int(z / cell_size)
        r = int(math.ceil(min_distance / cell_size)) + 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                nx_, nz_ = gx + dx, gz + dz
                if 0 <= nx_ < grid_w and 0 <= nz_ < grid_d:
                    idx = grid[nx_ + nz_ * grid_w]
                    if idx is not None:
                        sx, sz = samples[idx]
                        dist_sq = (sx - x) ** 2 + (sz - z) ** 2
                        if dist_sq < min_distance * min_distance:
                            return False
        return True

    samples: List[Tuple[float, float]] = []
    active: List[int] = []

    # Seed with a random initial point
    x0 = rng.uniform(0, width)
    z0 = rng.uniform(0, depth)
    samples.append((x0, z0))
    active.append(0)
    grid[grid_idx(x0, z0)] = 0

    while active:
        # Pick a random active index
        ai = rng.randrange(len(active))
        si = active[ai]
        cx, cz = samples[si]

        found = False
        for _ in range(k):
            # Random point in annulus [min_distance, 2*min_distance]
            angle = rng.uniform(0.0, 2.0 * math.pi)
            radius = rng.uniform(min_distance, 2.0 * min_distance)
            nx = cx + radius * math.cos(angle)
            nz = cz + radius * math.sin(angle)

            if 0.0 <= nx < width and 0.0 <= nz < depth:
                if neighbors_ok(nx, nz):
                    new_idx = len(samples)
                    samples.append((nx, nz))
                    active.append(new_idx)
                    grid[grid_idx(nx, nz)] = new_idx
                    found = True
                    break

        if not found:
            active.pop(ai)

    # Convert to integers; skip duplicates and check min_distance holds
    # after rounding (rounding can pull two points closer than min_distance).
    seen: set[tuple[int, int]] = set()
    int_samples: list[tuple[int, int]] = []
    for sx, sz in samples:
        ix, iz = int(sx), int(sz)
        if (ix, iz) in seen:
            continue
        # Verify the integer position doesn't violate min_distance
        too_close = False
        for (px, pz) in int_samples:
            dist_sq = (ix - px) ** 2 + (iz - pz) ** 2
            if dist_sq < min_distance * min_distance - 1e-9:
                too_close = True
                break
        if not too_close:
            seen.add((ix, iz))
            int_samples.append((ix, iz))

    yield from int_samples


# Need math for the module-level function
import math


# ---------------------------------------------------------------------------
# Weighted noise scatter
# ---------------------------------------------------------------------------

def weighted_noise_3d(
    box: Vec3IntBox,
    scale: float,
    threshold: float,
    rng: _random.Random,
) -> Iterator[Vec3Int]:
    """
    Yield integer (x, y, z) positions inside ``box`` where value noise exceeds
    ``threshold``.

    Implements simple value noise via a numpy random seed derived from ``rng``:
    a grid of random values at cell corners is computed, then trilinearly
    interpolated at each integer position.  Positions where the interpolated
    noise >= threshold are yielded.

    Args:
        box:       ((min_x, min_y, min_z), (max_x, max_y, max_z)) bounding box
                   (inclusive on both ends).
        scale:     Noise frequency scale; larger values → coarser blobs.
                   Typical values: 0.05–0.3.
        threshold: Noise value in [0, 1] above which a position is included.
                   0.0 → nearly everything; 1.0 → almost nothing.
        rng:       ``random.Random`` instance for reproducibility.

    Yields:
        (x, y, z) integer tuples inside the box that pass the noise threshold.
    """
    (min_x, min_y, min_z), (max_x, max_y, max_z) = box

    # Derive a numpy seed from the rng state
    np_seed = rng.randint(0, 2**31 - 1)
    np_rng = np.random.RandomState(np_seed)  # noqa: NPY002 (stable for v1)

    # Build a grid of random values at noise lattice corners
    # Lattice is scaled by 'scale': each lattice cell covers 1/scale blocks
    if scale <= 0:
        raise ValueError("scale must be positive")

    lx0 = int(math.floor(min_x * scale))
    ly0 = int(math.floor(min_y * scale))
    lz0 = int(math.floor(min_z * scale))
    lx1 = int(math.ceil(max_x * scale)) + 2
    ly1 = int(math.ceil(max_y * scale)) + 2
    lz1 = int(math.ceil(max_z * scale)) + 2

    # Lattice dimensions
    Lx = lx1 - lx0
    Ly = ly1 - ly0
    Lz = lz1 - lz0

    # Random values at lattice corners
    lattice = np_rng.rand(Lx, Ly, Lz)

    def _noise(x: int, y: int, z: int) -> float:
        """Trilinear value noise at integer position."""
        # Map to lattice space
        fx = x * scale - lx0
        fy = y * scale - ly0
        fz = z * scale - lz0

        ix = int(math.floor(fx))
        iy = int(math.floor(fy))
        iz_ = int(math.floor(fz))

        tx = fx - ix
        ty = fy - iy
        tz = fz - iz_

        # Clamp lattice indices
        def clamp(v: int, lo: int, hi: int) -> int:
            return max(lo, min(hi, v))

        ix0, ix1_ = clamp(ix, 0, Lx - 1), clamp(ix + 1, 0, Lx - 1)
        iy0, iy1_ = clamp(iy, 0, Ly - 1), clamp(iy + 1, 0, Ly - 1)
        iz0, iz1_ = clamp(iz_, 0, Lz - 1), clamp(iz_ + 1, 0, Lz - 1)

        # Trilinear blend
        c000 = lattice[ix0, iy0, iz0]
        c100 = lattice[ix1_, iy0, iz0]
        c010 = lattice[ix0, iy1_, iz0]
        c110 = lattice[ix1_, iy1_, iz0]
        c001 = lattice[ix0, iy0, iz1_]
        c101 = lattice[ix1_, iy0, iz1_]
        c011 = lattice[ix0, iy1_, iz1_]
        c111 = lattice[ix1_, iy1_, iz1_]

        return float(
            c000 * (1 - tx) * (1 - ty) * (1 - tz)
            + c100 * tx * (1 - ty) * (1 - tz)
            + c010 * (1 - tx) * ty * (1 - tz)
            + c110 * tx * ty * (1 - tz)
            + c001 * (1 - tx) * (1 - ty) * tz
            + c101 * tx * (1 - ty) * tz
            + c011 * (1 - tx) * ty * tz
            + c111 * tx * ty * tz
        )

    for x in range(min_x, max_x + 1):
        for y in range(min_y, max_y + 1):
            for z in range(min_z, max_z + 1):
                if _noise(x, y, z) >= threshold:
                    yield (x, y, z)
