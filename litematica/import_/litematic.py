"""
Read .litematic files back into the framework as :class:`~litematica.scene.scene.Scene` objects.

Each named region in the file becomes one :class:`ImportedRegionComponent`.
Air blocks are omitted — they would unnecessarily overwrite previously placed
blocks when the component is stamped into an existing scene.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Tuple

try:
    from litemapy import Schematic
except ImportError as e:
    raise SystemExit(
        "This module requires the 'litemapy' library.\n"
        "Install it with:\n"
        "  pip install litemapy\n"
    ) from e

from ..core.types import BlockState, Vec3Int

logger = logging.getLogger("litematica.import_")


def _translate_block_state(lm_bs) -> BlockState:
    """Translate a litemapy BlockState to our BlockState.

    litemapy's BlockState exposes:
    - ``.id`` — the namespaced block id string
    - ``.properties()`` — returns ``dict_items`` of ``(key, value)`` pairs
    """
    bid = lm_bs.id
    props: dict = dict(lm_bs.properties())
    return BlockState(bid, **props)


def _load_blocks_from_schematic(path: str) -> Dict[Vec3Int, BlockState]:
    """Load all non-air blocks from a .litematic file into a flat coordinate dict.

    Blocks from multiple regions are merged into a single space using each
    region's schematic offsets (``min_schem_x/y/z``). Positions are
    normalised so the minimum occupied coordinate is ``(0, 0, 0)``.

    This function is used by both :func:`load_litematic` and
    :class:`~litematica.core.component.StampComponent` (via the stamp cache).
    """
    schem = Schematic.load(str(path))
    raw: Dict[Vec3Int, BlockState] = {}

    for region_name, region in schem.regions.items():
        # min_schem_x/y/z give the region's origin in schematic space.
        ox = region.min_schem_x()
        oy = region.min_schem_y()
        oz = region.min_schem_z()

        for (rx, ry, rz) in region.block_positions():
            lm_bs = region[rx, ry, rz]
            if lm_bs.id == "minecraft:air":
                continue
            # Translate to schematic space
            wx = ox + rx
            wy = oy + ry
            wz = oz + rz
            raw[(wx, wy, wz)] = _translate_block_state(lm_bs)

    if not raw:
        return raw

    # Normalise: shift so minimum occupied position is (0, 0, 0).
    min_x = min(p[0] for p in raw)
    min_y = min(p[1] for p in raw)
    min_z = min(p[2] for p in raw)
    return {
        (x - min_x, y - min_y, z - min_z): bs
        for (x, y, z), bs in raw.items()
    }


def load_litematic(path: str | Path) -> "Scene":
    """Load a .litematic file as a Scene with one ImportedRegionComponent per region.

    The scene's name and author are taken from the schematic metadata.
    Each region in the file becomes a separate :class:`ImportedRegionComponent`
    so that structural groupings from the original file are preserved.

    Parameters
    ----------
    path:
        Path to the ``.litematic`` file.

    Returns
    -------
    Scene
        A scene containing the loaded blocks, ready to voxelize.
    """
    from litematica.scene.scene import Scene
    from litematica.core.component import ImportedRegionComponent

    path = Path(path)
    logger.info("Loading .litematic: %s", path)

    schem = Schematic.load(str(path))
    scene_name = schem.name or path.stem
    scene_author = schem.author or ""

    scene = Scene(name=scene_name, author=scene_author)

    for region_name, region in schem.regions.items():
        logger.debug("  Region %r", region_name)
        ox = region.min_schem_x()
        oy = region.min_schem_y()
        oz = region.min_schem_z()

        region_blocks: Dict[Vec3Int, BlockState] = {}
        for (rx, ry, rz) in region.block_positions():
            lm_bs = region[rx, ry, rz]
            if lm_bs.id == "minecraft:air":
                continue
            region_blocks[(ox + rx, oy + ry, oz + rz)] = _translate_block_state(lm_bs)

        if not region_blocks:
            logger.debug("    (empty region, skipped)")
            continue

        # Normalise per-region so positions start at (0,0,0)
        min_x = min(p[0] for p in region_blocks)
        min_y = min(p[1] for p in region_blocks)
        min_z = min(p[2] for p in region_blocks)
        normalised = {
            (x - min_x, y - min_y, z - min_z): bs
            for (x, y, z), bs in region_blocks.items()
        }

        comp = ImportedRegionComponent(blocks=normalised)
        scene.add_component(comp)
        logger.debug("    Loaded %d non-air blocks", len(normalised))

    logger.info("Scene %r: %d components loaded", scene_name, len(scene.components))
    return scene
