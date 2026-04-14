"""
Material system for assigning Minecraft blocks to shapes.

Materials determine which block is placed at each position. Materials
return :class:`BlockState` instances so that block-state properties
(``facing``, ``axis``, ``waterlogged``, ``level``, ``age``, ``half``,
glass-pane connections, etc.) flow end-to-end through Scene voxelization
and export.

For backward compatibility, materials may store palette entries as bare
strings (block IDs); these are coerced to :class:`BlockState` automatically.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable, ClassVar, List, Tuple
import random

from .types import Vec3, BlockState, BlockLike, to_block_state


# Type alias for block definition: (block_id_or_state, weight)
BlockDef = Tuple[BlockLike, float]


@runtime_checkable
class Material(Protocol):
    """
    Protocol for materials that select blocks based on position.

    Materials can be simple (random from palette) or complex
    (gradient, noise-based, position-dependent). Implementations
    should return a :class:`BlockState`. Returning a bare ``str``
    is also accepted; callers coerce via :func:`to_block_state`.
    """

    material_name: ClassVar[str]

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """
        Select a Minecraft block for the given position.

        Args:
            position: World position (x, y, z) of the block.
            normal: Optional outward-pointing unit surface normal ``(nx, ny,
                nz)`` at this voxel.  Populated by :class:`ShapeComponent`
                when ``pass_normals=True``; ``None`` otherwise.  Materials
                that are normal-aware (e.g. :class:`LayeredMaterial`,
                :class:`SlopeAwareMaterial`) inspect this value to choose
                orientation-specific blocks.  Materials that do not use
                normals must accept and silently ignore the parameter — all
                concrete implementations already satisfy this contract because
                the parameter defaults to ``None``.
            rng: Optional seeded :class:`random.Random` instance for
                reproducible block selection.  When ``None``, implementations
                may create their own or use the global RNG.

        Returns:
            BlockState for the selected block.
        """
        ...


@dataclass
class WeightedBlockMaterial:
    """
    Material that randomly selects from a weighted list of blocks.

    Palette entries may be plain block IDs (``"minecraft:stone"``) or
    full :class:`BlockState` instances; the cache normalizes both forms.
    """

    material_name: ClassVar[str] = "weighted"

    name: str
    description: str
    blocks: List[BlockDef]

    # Cached normalized weights and BlockStates
    _block_states: List[BlockState] = field(default_factory=list, init=False, repr=False)
    _weights: List[float] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self):
        """Normalize weights and coerce palette entries to BlockStates."""
        if not self.blocks:
            raise ValueError("Material must have at least one block")

        total = sum(w for _, w in self.blocks)
        if total <= 0:
            raise ValueError("Total weight must be positive")

        self._block_states = [to_block_state(b) for b, _ in self.blocks]
        self._weights = [w / total for _, w in self.blocks]

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """Randomly select a block according to weights."""
        if rng is None:
            rng = random.Random()
        return rng.choices(self._block_states, weights=self._weights, k=1)[0]

    def to_dict(self) -> dict:
        """Serialize to dictionary for YAML/JSON."""
        return {
            "type": "weighted",
            "name": self.name,
            "description": self.description,
            "blocks": [
                (b.id if isinstance(b, BlockState) else b, w)
                for b, w in self.blocks
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "WeightedBlockMaterial":
        """Deserialize from dictionary."""
        return cls(
            name=data.get("name", "custom"),
            description=data.get("description", ""),
            blocks=[tuple(b) for b in data["blocks"]],
        )


@dataclass
class GradientMaterial:
    """
    Material that blends between two materials along an axis.

    Useful for creating transitions between different textures
    based on height or other spatial coordinates.
    """

    material_name: ClassVar[str] = "gradient"

    material_a: Material
    material_b: Material
    axis: int = 1  # 0=x, 1=y (height), 2=z
    start: float = 0.0
    end: float = 10.0

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """Select a block based on the interpolated position along axis."""
        if rng is None:
            rng = random.Random()

        value = position[self.axis]

        if self.end == self.start:
            t = 0.5
        else:
            t = (value - self.start) / (self.end - self.start)
        t = max(0.0, min(1.0, t))  # Clamp to [0, 1]

        # Probabilistically choose based on interpolation
        if rng.random() < t:
            return to_block_state(self.material_b.select_block(position, normal, rng))
        else:
            return to_block_state(self.material_a.select_block(position, normal, rng))

    def to_dict(self) -> dict:
        """Serialize gradient to dictionary for YAML export."""
        return {
            'type': 'gradient',
            'material_a': self.material_a.to_dict(),
            'material_b': self.material_b.to_dict(),
            'axis': ['x', 'y', 'z'][self.axis],
            'start': self.start,
            'end': self.end
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'GradientMaterial':
        """Deserialize gradient from dictionary."""
        # Import here to avoid circular imports
        from ..scene.serialization import _dict_to_material

        material_a = _dict_to_material(data['material_a'])
        material_b = _dict_to_material(data['material_b'])

        axis_map = {'x': 0, 'y': 1, 'z': 2}
        axis = axis_map[data['axis']]

        return cls(
            material_a=material_a,
            material_b=material_b,
            axis=axis,
            start=data['start'],
            end=data['end']
        )

    @classmethod
    def vertical(cls, material_a: Material, material_b: Material,
                 start: float, end: float) -> 'GradientMaterial':
        """Create vertical (Y-axis) gradient - most common use case."""
        return cls(material_a, material_b, axis=1, start=start, end=end)

    @classmethod
    def horizontal_x(cls, material_a: Material, material_b: Material,
                     start: float, end: float) -> 'GradientMaterial':
        """Create horizontal X-axis gradient."""
        return cls(material_a, material_b, axis=0, start=start, end=end)

    @classmethod
    def horizontal_z(cls, material_a: Material, material_b: Material,
                     start: float, end: float) -> 'GradientMaterial':
        """Create horizontal Z-axis gradient."""
        return cls(material_a, material_b, axis=2, start=start, end=end)


@dataclass
class SingleBlockMaterial:
    """Simple material that always returns the same block."""

    material_name: ClassVar[str] = "single"

    block_id: BlockLike

    def __post_init__(self) -> None:
        # Normalize once so select_block doesn't re-coerce per call.
        self._block_state: BlockState = to_block_state(self.block_id)

    def select_block(
        self,
        position: Vec3,
        normal: Vec3 | None = None,
        rng: random.Random | None = None,
    ) -> BlockState:
        """Always return the same BlockState."""
        return self._block_state
