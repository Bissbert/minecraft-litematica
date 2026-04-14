"""
Operations for transforming and combining shapes.

CSG (Constructive Solid Geometry) operations:
- Union: Combine shapes (min of SDFs)
- Intersection: Keep only overlapping regions (max of SDFs)
- Difference: Subtract shapes from a base (max with negated SDFs)

Transform operations:
- TransformedShape: Apply arbitrary 3D transform to a shape
- translate(), rotate_x/y/z(): Convenience functions
"""

from .csg import (
    TransformedShape,
    Union,
    Intersection,
    Difference,
)

from .transforms import (
    translate,
    rotate_x,
    rotate_y,
    rotate_z,
    scale,
)

from .array import (
    LinearArray,
    RadialArray,
    Mirror,
    GridPattern,
)

__all__ = [
    # CSG
    "TransformedShape",
    "Union",
    "Intersection",
    "Difference",
    # Transforms
    "translate",
    "rotate_x",
    "rotate_y",
    "rotate_z",
    "scale",
    # Array / Mirror / Pattern (Workstream C.2)
    "LinearArray",
    "RadialArray",
    "Mirror",
    "GridPattern",
]
