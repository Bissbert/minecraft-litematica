"""Template-based structure generators.

Only the framework base class and the ``farms`` subpackage are provided.
Architectural-style builders (medieval, fantasy, asian, ...) have been
removed; use the core Scene/Shape/Material APIs to build custom
structures, or the functional generators under ``templates.farms``.
"""

from .base import TemplateBuilder
from . import farms

__all__ = ["TemplateBuilder", "farms"]
