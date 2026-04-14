"""
Scene composition built on the Component model.

A :class:`Scene` is an ordered list of :class:`Component`s. Components
contribute blocks via a shared :class:`BuildContext` over one or more
passes (see ``litematica.core.component``). The legacy shape+material
``SceneElement`` is now an alias for :class:`ShapeComponent`, and
:meth:`Scene.add` still constructs one to keep existing call sites working.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Self
import random

from ..core.component import (
    BuildContext,
    Component,
    ShapeComponent,
)
from ..core.material import Material
from ..core.shape import BaseShape
from ..core.transform import Transform
from ..core.types import BlockState, Vec3Int


# Backward-compatible alias: the old SceneElement *was* a shape+material+
# transform bundle, which is exactly what ShapeComponent is now.
SceneElement = ShapeComponent


@dataclass
class Scene:
    """A list of components rendered together into one block dictionary.

    Attributes:
        name: Scene name (shown in Litematica).
        author: Author name.
        description: Optional description.
        seed: Random seed for reproducible material selection.
        components: Ordered list of components contributing to the build.
    """

    name: str = "Untitled Scene"
    author: str = "LitematicaFramework"
    description: str = ""
    seed: int | None = None
    components: List[Component] = field(default_factory=list)
    _voxel_cache: Dict[Vec3Int, BlockState] | None = field(
        default=None, init=False, repr=False
    )

    # ------------------------------------------------------------------ #
    # Backward-compat: ``elements`` historically meant the shape-bundle list.
    # Serialization still calls ``scene.elements``; expose just the
    # ShapeComponent subset so old YAML round-trips keep working.
    # ------------------------------------------------------------------ #
    @property
    def elements(self) -> List[ShapeComponent]:
        """Return only the :class:`ShapeComponent`s in this scene (read-only view)."""
        return [c for c in self.components if isinstance(c, ShapeComponent)]

    # ------------------------------------------------------------------ #
    # Mutation
    # ------------------------------------------------------------------ #

    def add(
        self,
        shape: BaseShape,
        material: Material,
        transform: Transform | None = None,
        shell_thickness: float = 0.0,
        name: str = "",
    ) -> Self:
        """Add a shape+material to the scene as a :class:`ShapeComponent`."""
        component = ShapeComponent(
            shape=shape,
            material=material,
            transform=transform or Transform.identity(),
            shell_thickness=shell_thickness,
            name=name,
        )
        return self.add_component(component)

    def add_element(self, element: ShapeComponent) -> Self:
        """Add a pre-constructed :class:`ShapeComponent` (legacy alias)."""
        return self.add_component(element)

    def add_component(self, component: Component) -> Self:
        """Append a component and invalidate the voxel cache."""
        self.components.append(component)
        self._voxel_cache = None
        return self

    # ------------------------------------------------------------------ #
    # Build
    # ------------------------------------------------------------------ #

    def voxelize(self) -> Dict[Vec3Int, BlockState]:
        """Run all components grouped by pass index and return placed blocks.

        Components are grouped by their ``passes`` declaration. Lower
        pass indices run first; within a pass, components run in the
        order they were added. All components share one
        :class:`BuildContext`, so a pass-1 component can read the blocks
        a pass-0 component placed.
        """
        if self._voxel_cache is not None:
            return self._voxel_cache

        ctx = BuildContext(rng=random.Random(self.seed))

        if self.components:
            all_passes = sorted({p for c in self.components for p in c.passes})
        else:
            all_passes = []

        for pass_index in all_passes:
            ctx.pass_index = pass_index
            for component in self.components:
                if pass_index in component.passes:
                    component.build(ctx)

        self._voxel_cache = ctx.blocks
        return ctx.blocks

    def compute_bounds(self) -> Tuple[Vec3Int, Vec3Int]:
        """Compute the AABB of all placed blocks (uses cached voxelization)."""
        blocks = self.voxelize()
        if not blocks:
            return ((0, 0, 0), (0, 0, 0))

        positions = blocks.keys()
        xs = [p[0] for p in positions]
        ys = [p[1] for p in positions]
        zs = [p[2] for p in positions]
        return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

    # ------------------------------------------------------------------ #
    # I/O
    # ------------------------------------------------------------------ #

    def save_litematic(self, path: str) -> None:
        """Export the scene to a ``.litematic`` file."""
        from ..export.litematic import export_scene
        export_scene(self, path)

    def save_yaml(self, path: str) -> None:
        """Save scene definition to YAML (only ShapeComponents are serialized)."""
        from .serialization import save_scene_yaml
        save_scene_yaml(self, path)

    def save_json(self, path: str) -> None:
        """Save scene definition to JSON (only ShapeComponents are serialized)."""
        from .serialization import save_scene_json
        save_scene_json(self, path)

    @classmethod
    def load_yaml(cls, path: str) -> "Scene":
        """Load a Scene from a YAML file."""
        from .serialization import load_scene_yaml
        return load_scene_yaml(path)

    @classmethod
    def load_json(cls, path: str) -> "Scene":
        """Load a Scene from a JSON file."""
        from .serialization import load_scene_json
        return load_scene_json(path)
