"""Common type aliases and the BlockState core type."""

from __future__ import annotations

from typing import Tuple, Union

# 3D coordinates as floats (for geometry calculations)
Vec3 = Tuple[float, float, float]

# 3D coordinates as integers (for block positions)
Vec3Int = Tuple[int, int, int]

# Bounding box: (min_corner, max_corner)
BoundingBox = Tuple[Vec3, Vec3]


class BlockState:
    """A Minecraft block ID with optional state properties.

    Mirrors litemapy's ``BlockState(id, **properties)`` constructor so call
    sites can swap one for the other with only an import change. Instances
    are immutable, hashable, and usable as dict keys or set members.

    Properties are normalized to a sorted tuple of ``(key, str_value)`` pairs
    so two BlockStates with the same logical properties compare equal
    regardless of construction order.
    """

    __slots__ = ("id", "properties")

    id: str
    properties: Tuple[Tuple[str, str], ...]

    def __init__(self, id: str, **properties: object) -> None:
        self.id = id
        self.properties = tuple(
            sorted((k, str(v)) for k, v in properties.items())
        )

    def with_properties(self, **kwargs: object) -> "BlockState":
        """Return a new BlockState with the given properties merged in."""
        merged = dict(self.properties)
        merged.update((k, str(v)) for k, v in kwargs.items())
        return BlockState(self.id, **merged)

    def to_litemapy_kwargs(self) -> dict:
        """Return properties as a dict suitable for ``litemapy.BlockState(**kw)``."""
        return dict(self.properties)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BlockState):
            return NotImplemented
        return self.id == other.id and self.properties == other.properties

    def __hash__(self) -> int:
        return hash((self.id, self.properties))

    def __repr__(self) -> str:
        if not self.properties:
            return f"BlockState({self.id!r})"
        props = ", ".join(f"{k}={v!r}" for k, v in self.properties)
        return f"BlockState({self.id!r}, {props})"


# Common singletons
AIR = BlockState("minecraft:air")


# Type alias accepted anywhere a block can be specified.
BlockLike = Union[str, BlockState]


def to_block_state(x: BlockLike) -> BlockState:
    """Coerce a string block ID or BlockState to a BlockState."""
    if isinstance(x, BlockState):
        return x
    return BlockState(x)
