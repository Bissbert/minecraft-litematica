"""
Convenience functions for transforming shapes.

These create TransformedShape instances with common transformations,
providing a fluent API for shape manipulation.
"""

from ..core.shape import BaseShape
from ..core.transform import Transform
from .csg import TransformedShape


def translate(shape: BaseShape, x: float, y: float, z: float) -> TransformedShape:
    """
    Translate (move) a shape by the given offset.

    Args:
        shape: The shape to translate
        x, y, z: Translation amounts

    Returns:
        TransformedShape with translation applied

    Example:
        moved_sphere = translate(Sphere(5), 10, 20, 30)
    """
    return TransformedShape(
        shape=shape,
        transform=Transform.translation(x, y, z),
    )


def rotate_x(shape: BaseShape, angle_deg: float) -> TransformedShape:
    """
    Rotate a shape around the X axis.

    Args:
        shape: The shape to rotate
        angle_deg: Rotation angle in degrees

    Returns:
        TransformedShape with rotation applied

    Example:
        tilted_torus = rotate_x(Torus(10, 3), 45)
    """
    return TransformedShape(
        shape=shape,
        transform=Transform.rotation_x(angle_deg),
    )


def rotate_y(shape: BaseShape, angle_deg: float) -> TransformedShape:
    """
    Rotate a shape around the Y axis.

    Args:
        shape: The shape to rotate
        angle_deg: Rotation angle in degrees

    Returns:
        TransformedShape with rotation applied
    """
    return TransformedShape(
        shape=shape,
        transform=Transform.rotation_y(angle_deg),
    )


def rotate_z(shape: BaseShape, angle_deg: float) -> TransformedShape:
    """
    Rotate a shape around the Z axis.

    Args:
        shape: The shape to rotate
        angle_deg: Rotation angle in degrees

    Returns:
        TransformedShape with rotation applied
    """
    return TransformedShape(
        shape=shape,
        transform=Transform.rotation_z(angle_deg),
    )


def scale(shape: BaseShape, factor: float) -> TransformedShape:
    """
    Uniformly scale a shape.

    Note: Non-uniform scaling is not directly supported because it
    distorts the SDF in complex ways. For non-uniform scaling,
    consider creating the shape with the desired dimensions directly.

    Args:
        shape: The shape to scale
        factor: Scale factor (> 1 enlarges, < 1 shrinks)

    Returns:
        TransformedShape with scaling applied
    """
    return TransformedShape(
        shape=shape,
        transform=Transform.scale(factor),
    )


def transform(shape: BaseShape, xform: Transform) -> TransformedShape:
    """
    Apply an arbitrary transformation to a shape.

    Args:
        shape: The shape to transform
        xform: The transformation to apply

    Returns:
        TransformedShape with transformation applied

    Example:
        # Rotate then translate
        xform = Transform.rotation_x(45).then(Transform.translation(0, 10, 0))
        result = transform(sphere, xform)
    """
    return TransformedShape(shape=shape, transform=xform)
