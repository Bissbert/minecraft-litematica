"""Base class for parametric structure templates."""
from abc import ABC, abstractmethod
from ..scene.scene import Scene


class TemplateBuilder(ABC):
    """Abstract base for parametric structure templates.

    Mirrors the BaseShape pattern from litematica.core.shape.
    All template builders should inherit from this class and implement
    the build() method to generate their structures.
    """

    @abstractmethod
    def build(self) -> Scene:
        """Generate complete structure as Scene.

        Returns:
            Scene: Complete structure ready for export to .litematic format
        """
        pass
