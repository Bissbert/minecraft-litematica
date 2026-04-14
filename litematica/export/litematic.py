"""
Export scenes to Litematica .litematic format.

Uses the litemapy library to create schematic files that can be
loaded by the Litematica mod in Minecraft. Internally, scenes carry
:class:`litematica.core.types.BlockState` instances; this module
translates them to ``litemapy.BlockState`` at the boundary.

Multi-region export
-------------------
When ``multi_region=True`` is passed to :func:`export_scene`, the block set
is partitioned into connected clusters (6-neighbourhood adjacency, BFS) and
each cluster becomes a separate ``Region`` in the ``.litematic`` file.

Splitting heuristic (documented):
  Only split when there are ≥ 2 clusters AND the largest cluster occupies
  < 50 % of the total bounding-box volume.  If one cluster dominates the
  bounding box, packing into a single region wastes less metadata and is
  more Litematica-friendly; splitting would create one huge region and
  several tiny satellites with no file-size benefit.
"""

from __future__ import annotations

import logging
from collections import deque
from typing import Dict, List, Set, TYPE_CHECKING

try:
    from litemapy import Schematic, Region
    from litemapy import BlockState as LitemapyBlockState
except ImportError as e:
    raise SystemExit(
        "This module requires the 'litemapy' library.\n"
        "Install it with:\n"
        "  pip install litemapy\n"
    ) from e

if TYPE_CHECKING:
    from ..scene.scene import Scene

from ..core.types import BlockState

logger = logging.getLogger("litematica.export")


# Cache keyed on our hashable BlockState (id + properties).
_BLOCKSTATE_CACHE: Dict[BlockState, LitemapyBlockState] = {}


def _to_litemapy(block: BlockState) -> LitemapyBlockState:
    """Translate our BlockState to a cached litemapy BlockState."""
    cached = _BLOCKSTATE_CACHE.get(block)
    if cached is None:
        cached = LitemapyBlockState(block.id, **block.to_litemapy_kwargs())
        _BLOCKSTATE_CACHE[block] = cached
    return cached


# ---------------------------------------------------------------------------
# Connected-components partitioning (for multi-region export)
# ---------------------------------------------------------------------------

_NEIGHBOURS_6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _find_clusters(positions: Set) -> List[Set]:
    """Partition *positions* into connected clusters via 6-neighbourhood BFS.

    Returns a list of sets, one per cluster, in descending size order.
    Expects ≤ 10⁵ blocks; for larger builds consider pre-chunking.
    """
    remaining = set(positions)
    clusters: List[Set] = []

    while remaining:
        # Pick an arbitrary seed
        seed = next(iter(remaining))
        cluster: Set = set()
        queue: deque = deque([seed])
        remaining.discard(seed)

        while queue:
            pos = queue.popleft()
            cluster.add(pos)
            x, y, z = pos
            for dx, dy, dz in _NEIGHBOURS_6:
                nb = (x + dx, y + dy, z + dz)
                if nb in remaining:
                    remaining.discard(nb)
                    queue.append(nb)

        clusters.append(cluster)

    clusters.sort(key=len, reverse=True)
    return clusters


def _cluster_bbox_volume(cluster: Set) -> int:
    xs = [p[0] for p in cluster]
    ys = [p[1] for p in cluster]
    zs = [p[2] for p in cluster]
    return (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1)


def _build_region_for_cluster(cluster: Set, blocks: Dict) -> Region:
    """Build a litemapy Region containing only the blocks in *cluster*."""
    xs = [p[0] for p in cluster]
    ys = [p[1] for p in cluster]
    zs = [p[2] for p in cluster]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    width = max_x - min_x + 1
    height = max_y - min_y + 1
    length = max_z - min_z + 1
    # Region(ox, oy, oz, width, height, length) — ox/oy/oz are the schematic
    # origin of this region, used so blocks land at the correct world position.
    region = Region(min_x, min_y, min_z, width, height, length)
    for pos in cluster:
        x, y, z = pos
        region[x - min_x, y - min_y, z - min_z] = _to_litemapy(blocks[pos])
    return region


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def export_scene(scene: "Scene", output_path: str, *, multi_region: bool = False) -> None:
    """Voxelize ``scene`` and write it to ``output_path`` as ``.litematic``.

    Parameters
    ----------
    scene:
        The scene to export.
    output_path:
        Destination file path (should end in ``.litematic``).
    multi_region:
        When ``True``, attempt to split the block set into per-cluster
        ``Region`` objects (see module docstring for the splitting heuristic).
        Defaults to ``False`` (single-region, existing behaviour).
    """
    logger.info("Voxelizing scene '%s'...", scene.name)
    blocks = scene.voxelize()

    if not blocks:
        raise ValueError("Scene generated no blocks - nothing to export")

    logger.info("Generated %d blocks", len(blocks))

    author = scene.author or "LitematicaFramework"

    if multi_region:
        _export_multi_region(scene.name, author, scene.description, blocks, output_path)
    else:
        _export_single_region(scene.name, author, scene.description, blocks, output_path)


def _export_single_region(
    name: str, author: str, description: str, blocks: Dict, output_path: str
) -> None:
    """Pack all blocks into one Region and save."""
    positions = list(blocks.keys())
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    width = max_x - min_x + 1
    height = max_y - min_y + 1
    length = max_z - min_z + 1

    logger.info("Region size: %d x %d x %d", width, height, length)

    region = Region(0, 0, 0, width, height, length)
    for (wx, wy, wz), block in blocks.items():
        region[wx - min_x, wy - min_y, wz - min_z] = _to_litemapy(block)

    logger.info("Creating schematic...")
    schematic: Schematic = region.as_schematic(
        name=name,
        author=author,
        description=description,
    )
    schematic.save(output_path)
    logger.info("Saved: %s", output_path)


def _export_multi_region(
    name: str, author: str, description: str, blocks: Dict, output_path: str
) -> None:
    """Partition blocks into connected clusters; each cluster becomes a Region.

    Splitting heuristic:
    - Only split when there are ≥ 2 clusters AND the largest cluster's
      bounding-box volume is < 50 % of the total bounding-box volume.
    - Otherwise fall back to single-region export.
    """
    positions = set(blocks.keys())
    clusters = _find_clusters(positions)
    logger.info("Found %d connected cluster(s)", len(clusters))

    should_split = False
    if len(clusters) >= 2:
        # Compute total bounding-box volume
        all_xs = [p[0] for p in positions]
        all_ys = [p[1] for p in positions]
        all_zs = [p[2] for p in positions]
        total_vol = (
            (max(all_xs) - min(all_xs) + 1)
            * (max(all_ys) - min(all_ys) + 1)
            * (max(all_zs) - min(all_zs) + 1)
        )
        largest_vol = _cluster_bbox_volume(clusters[0])
        if largest_vol < total_vol * 0.5:
            should_split = True
            logger.info(
                "Splitting into %d regions (largest cluster %.1f%% of total bbox)",
                len(clusters),
                100.0 * largest_vol / total_vol,
            )
        else:
            logger.info(
                "Largest cluster occupies %.1f%% of bbox — falling back to single-region",
                100.0 * largest_vol / total_vol,
            )

    if not should_split:
        _export_single_region(name, author, description, blocks, output_path)
        return

    regions: Dict[str, Region] = {}
    for i, cluster in enumerate(clusters):
        region = _build_region_for_cluster(cluster, blocks)
        regions[f"region_{i}"] = region
        logger.debug("  region_%d: %d blocks", i, len(cluster))

    schematic = Schematic(
        name=name,
        author=author,
        description=description,
        regions=regions,
    )
    schematic.save(output_path)
    logger.info("Saved %d-region schematic: %s", len(regions), output_path)
