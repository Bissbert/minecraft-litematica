"""Scene analysis tools for the Litematica framework.

Re-exports:
    - :func:`compute_light_levels` — BFS light propagation, returns 3-D numpy array
    - :func:`find_dark_spawn_spots` — list air positions below spawn threshold
    - :data:`LIGHT_SOURCES` — ``block_id → emission_level`` mapping
"""

from .lighting import compute_light_levels, find_dark_spawn_spots, LIGHT_SOURCES

__all__ = [
    "compute_light_levels",
    "find_dark_spawn_spots",
    "LIGHT_SOURCES",
]
