"""Declarative Y-layout helper for parametric farm builders.

:class:`LayerStack` replaces ad-hoc ``_y_cf_for_layer`` / ``_t6_struct_y`` math
with a dictionary of named :class:`Layer` objects that each know their own
``min_y``, ``max_y``, ``center_y``, and repetition positions.  Any farm
builder can construct one stack at init time and then query it by name
instead of deriving offsets arithmetically.

Example::

    stack = LayerStack(base_y=0)
    stack.add("collection",    height=3)
    stack.add("hopper_chain",  height=1)
    stack.add("water_cascade", height=max_offset + 1)
    cactus = stack.add("cactus_layer", height=4, count=layers, stride=stride)

    y_floor   = cactus.min_y          # bottom of first cactus layer
    y_layer_2 = cactus.y_for(1)       # bottom of second repetition
    total_h   = stack.top_y + 1       # overall structure height
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Layer:
    """A named vertical band in the farm layout.

    Parameters
    ----------
    name:
        Unique identifier within the enclosing :class:`LayerStack`.
    height:
        Number of Y blocks per single repetition.
    count:
        How many times this layer is repeated back-to-back.  Defaults to 1.
    stride:
        Extra Y gap between repetitions.  If 0, repetitions are contiguous
        (the next repetition starts immediately after the previous one ends).
    min_y:
        World-Y of the bottom block of the first repetition.  Set by
        :meth:`LayerStack.add` — do not set manually.
    """

    name: str
    height: int
    count: int = 1
    stride: int = 0
    min_y: int = 0   # populated by LayerStack.add()

    # ------------------------------------------------------------------
    # Derived geometry
    # ------------------------------------------------------------------

    @property
    def total_height(self) -> int:
        """Total Y span covered by all repetitions (inclusive)."""
        if self.count <= 1:
            return self.height
        return self.height + (self.count - 1) * (self.stride or self.height)

    @property
    def max_y(self) -> int:
        """World-Y of the topmost block (last repetition, top row)."""
        return self.min_y + self.total_height - 1

    @property
    def center_y(self) -> int:
        """World-Y of the vertical centre of the entire layer group."""
        return self.min_y + self.total_height // 2

    # ------------------------------------------------------------------
    # Per-repetition access
    # ------------------------------------------------------------------

    def y_for(self, index: int = 0) -> int:
        """Return the bottom-Y of repetition *index* (0-based).

        Raises :exc:`IndexError` for out-of-range indices.
        """
        if index < 0 or index >= self.count:
            raise IndexError(
                f"layer {self.name!r} has {self.count} repetition(s); "
                f"index {index} is out of range"
            )
        return self.min_y + index * (self.stride or self.height)


@dataclass
class LayerStack:
    """Ordered, named collection of :class:`Layer` objects.

    Layers are added bottom-to-top via :meth:`add`.  Each layer is placed
    immediately above the previous one (``min_y = prev.max_y + 1``).  The
    internal cursor advances automatically.

    Parameters
    ----------
    base_y:
        World-Y of the very first block in the stack.  Defaults to 0.

    Example::

        stack = LayerStack(base_y=0)
        coll  = stack.add("collection",    height=3)
        hop   = stack.add("hopper_chain",  height=1)
        water = stack.add("water_cascade", height=max_offset + 1)
        cacti = stack.add("cactus_layer",  height=4, count=layers, stride=stride)

        assert coll.min_y == 0
        assert hop.min_y  == 3
    """

    base_y: int = 0
    layers: Dict[str, Layer] = field(default_factory=dict)
    _cursor: int = field(init=False)

    def __post_init__(self) -> None:
        self._cursor = self.base_y

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    def add(
        self,
        name: str,
        height: int,
        count: int = 1,
        stride: int = 0,
    ) -> Layer:
        """Append a new layer above all previous layers and return it.

        Parameters
        ----------
        name:
            Must be unique within this stack.
        height:
            Y blocks per single repetition.
        count:
            Number of repetitions (≥1).
        stride:
            Extra Y gap between repetitions.  0 means contiguous.

        Raises
        ------
        ValueError:
            If *name* is already registered in this stack.
        """
        if name in self.layers:
            raise ValueError(
                f"Duplicate layer name {name!r} in LayerStack. "
                "Each layer must have a unique name."
            )
        layer = Layer(
            name=name,
            height=height,
            count=count,
            stride=stride,
            min_y=self._cursor,
        )
        self.layers[name] = layer
        self._cursor = layer.max_y + 1
        return layer

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def get(self, name: str) -> Layer:
        """Return the :class:`Layer` registered under *name*.

        Raises :exc:`KeyError` if the name is not found.
        """
        return self.layers[name]

    @property
    def top_y(self) -> int:
        """World-Y of the topmost occupied block across all layers.

        Returns ``base_y - 1`` if no layers have been added yet.
        """
        return self._cursor - 1
