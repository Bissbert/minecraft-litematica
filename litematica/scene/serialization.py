"""
Scene serialization to YAML and JSON formats.

Scenes can be saved to human-readable files and reloaded later,
enabling reproducible builds and version control of designs.
"""

from __future__ import annotations
import dataclasses
import warnings
from pathlib import Path
from typing import Any, Dict, TYPE_CHECKING

import json

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

if TYPE_CHECKING:
    from .scene import Scene, SceneElement

from ..core.component import (
    ShapeComponent,
    COMPONENT_REGISTRY,
    get_component_registry_name,
    ImportedRegionComponent,
)
from ..core.shape import BaseShape
from ..core.material import Material, WeightedBlockMaterial
from ..core.transform import Transform
from ..shapes import SHAPE_REGISTRY


def scene_to_dict(scene: "Scene") -> Dict[str, Any]:
    """Convert a Scene to a serializable dictionary.

    :class:`ShapeComponent`s are serialized via the existing element format.
    Components registered in :data:`COMPONENT_REGISTRY` are serialized using
    ``dataclasses.asdict`` with special handling for
    :class:`ImportedRegionComponent` (its ``blocks`` dict is omitted — it is
    too large for YAML and cannot be round-tripped via text).
    Other unrecognized component types emit a warning and are skipped.
    """
    elements: list = []
    for component in scene.components:
        if isinstance(component, ShapeComponent):
            elements.append(_element_to_dict(component))
            continue

        reg_name = get_component_registry_name(type(component))
        if reg_name is not None:
            elem = _registered_component_to_dict(reg_name, component)
            if elem is not None:
                elements.append(elem)
            continue

        warnings.warn(
            f"Skipping non-ShapeComponent {type(component).__name__} "
            f"during serialization (only ShapeComponents and registered "
            f"components are serializable).",
            stacklevel=2,
        )

    return {
        "name": scene.name,
        "author": scene.author,
        "description": scene.description,
        "seed": scene.seed,
        "elements": elements,
    }


def _registered_component_to_dict(
    reg_name: str, component: Any
) -> Dict[str, Any] | None:
    """Serialize a registry-registered component to a dict.

    For :class:`ImportedRegionComponent`, the ``blocks`` field is omitted
    because it can contain millions of entries and is not suitable for YAML.
    A warning is emitted to inform the caller.
    """
    if isinstance(component, ImportedRegionComponent):
        warnings.warn(
            "ImportedRegionComponent.blocks is too large to serialize to YAML; "
            "the component will be skipped. Re-stamp from the original "
            ".litematic path instead of serializing imported blocks.",
            stacklevel=3,
        )
        return None

    # Use dataclasses.asdict for all other registered components.
    # Private fields (starting with _) are skipped.
    try:
        raw = dataclasses.asdict(component)
    except TypeError:
        warnings.warn(
            f"Could not serialize {type(component).__name__} via dataclasses.asdict; "
            "skipping.",
            stacklevel=3,
        )
        return None

    # Drop private/dunder fields
    cleaned = {k: v for k, v in raw.items() if not k.startswith("_")}
    cleaned["type"] = reg_name
    return cleaned


def _element_to_dict(element: ShapeComponent) -> Dict[str, Any]:
    """Convert a ShapeComponent to dictionary."""
    result: Dict[str, Any] = {}

    if element.name:
        result["name"] = element.name

    result["shape"] = _shape_to_dict(element.shape)
    result["material"] = _material_to_dict(element.material)
    result["shell_thickness"] = element.shell_thickness

    if not element.transform.is_identity():
        result["transform"] = element.transform.to_dict()

    return result


def _shape_to_dict(shape: BaseShape) -> Dict[str, Any]:
    """
    Serialize a shape using its registered type name.

    Shapes should implement to_dict() for proper serialization.
    """
    if hasattr(shape, "to_dict"):
        return shape.to_dict()

    # Fallback: use class name and dataclass fields
    shape_type = getattr(type(shape), "shape_name", type(shape).__name__.lower())
    result = {"type": shape_type}

    # Try to extract dataclass fields
    if hasattr(shape, "__dataclass_fields__"):
        for field_name in shape.__dataclass_fields__:
            if not field_name.startswith("_"):
                value = getattr(shape, field_name)
                # Skip class variables and callables
                if not callable(value) and field_name not in ("shape_name", "shape_description", "parameters"):
                    result[field_name] = value

    return result


def _material_to_dict(material: Material) -> str | Dict[str, Any]:
    """
    Serialize a material.

    For preset materials, just return the name string.
    For custom materials, return full definition.
    """
    if isinstance(material, WeightedBlockMaterial):
        # Just return preset name for standard materials
        return material.name

    if hasattr(material, "to_dict"):
        return material.to_dict()

    return {"type": "unknown"}


def dict_to_scene(data: Dict[str, Any]) -> "Scene":
    """Reconstruct a Scene from a dictionary.

    Handles both :class:`ShapeComponent`-style element entries and entries
    for components registered in :data:`COMPONENT_REGISTRY` (identified by
    the presence of a ``"type"`` key whose value is in the registry).
    """
    from .scene import Scene

    scene = Scene(
        name=data.get("name", "Untitled"),
        author=data.get("author", ""),
        description=data.get("description", ""),
        seed=data.get("seed"),
    )

    for elem_data in data.get("elements", []):
        component = _dict_to_component(elem_data)
        if component is not None:
            scene.add_component(component)

    return scene


def _dict_to_component(data: Dict[str, Any]):
    """Convert dictionary to an appropriate Component subclass.

    If ``data`` has a ``"type"`` key that is in :data:`COMPONENT_REGISTRY`,
    instantiate the registered component class.  Otherwise fall back to the
    legacy ShapeComponent path (which expects ``"shape"`` and ``"material"``
    keys).
    """
    comp_type = data.get("type")

    # Registered non-shape component
    if comp_type is not None and comp_type in COMPONENT_REGISTRY:
        cls = COMPONENT_REGISTRY[comp_type]
        fields = {k: v for k, v in data.items() if k != "type"}
        # Convert list offsets back to tuples where needed
        for field_name in ("offset",):
            if field_name in fields and isinstance(fields[field_name], list):
                fields[field_name] = tuple(fields[field_name])
        return cls(**fields)

    # Legacy ShapeComponent path (may also have a "type" key from shape data)
    if "shape" in data and "material" in data:
        return _dict_to_element(data)

    warnings.warn(
        f"Cannot deserialize element with type={comp_type!r}; skipping.",
        stacklevel=2,
    )
    return None


def _dict_to_element(data: Dict[str, Any]) -> ShapeComponent:
    """Convert dictionary to ShapeComponent."""
    shape = _dict_to_shape(data["shape"])
    material = _dict_to_material(data["material"])
    transform = _dict_to_transform(data.get("transform", {}))

    return ShapeComponent(
        name=data.get("name", ""),
        shape=shape,
        material=material,
        transform=transform,
        shell_thickness=data.get("shell_thickness", 0.0),
    )


def _dict_to_shape(data: Dict[str, Any]) -> BaseShape:
    """Convert dictionary to shape instance."""
    shape_type = data.get("type", "").lower()

    if shape_type not in SHAPE_REGISTRY:
        raise ValueError(f"Unknown shape type: {shape_type}")

    shape_class = SHAPE_REGISTRY[shape_type]

    # Try from_dict if available
    if hasattr(shape_class, "from_dict"):
        return shape_class.from_dict(data)

    # Otherwise construct from remaining keys
    params = {k: v for k, v in data.items() if k != "type"}
    return shape_class(**params)


def _dict_to_material(data: str | Dict[str, Any]) -> Material:
    """Convert dictionary or string to material instance."""
    from ..materials import get_preset, PRESETS

    # String = preset name
    if isinstance(data, str):
        return get_preset(data)

    # Dictionary with type
    material_type = data.get("type", "preset")

    if material_type == "preset":
        return get_preset(data.get("name", "plain"))

    if material_type == "weighted":
        return WeightedBlockMaterial.from_dict(data)

    if material_type == "gradient":
        from ..core.material import GradientMaterial
        return GradientMaterial.from_dict(data)

    # Fallback to plain preset
    return get_preset("plain")


def _dict_to_transform(data: Dict[str, Any]) -> Transform:
    """Convert dictionary to Transform instance."""
    if not data:
        return Transform.identity()
    return Transform.from_dict(data)


# ============================================================
# File I/O
# ============================================================

def save_scene_yaml(scene: "Scene", path: str | Path) -> None:
    """
    Save scene to YAML file.

    Args:
        scene: Scene to save
        path: Output file path
    """
    if not YAML_AVAILABLE:
        raise ImportError(
            "PyYAML is required for YAML support.\n"
            "Install with: pip install pyyaml"
        )

    data = scene_to_dict(scene)
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def load_scene_yaml(path: str | Path) -> "Scene":
    """
    Load scene from YAML file.

    Args:
        path: Input file path

    Returns:
        Scene instance
    """
    if not YAML_AVAILABLE:
        raise ImportError(
            "PyYAML is required for YAML support.\n"
            "Install with: pip install pyyaml"
        )

    with open(path, "r") as f:
        data = yaml.safe_load(f)
    return dict_to_scene(data)


def save_scene_json(scene: "Scene", path: str | Path) -> None:
    """
    Save scene to JSON file.

    Args:
        scene: Scene to save
        path: Output file path
    """
    data = scene_to_dict(scene)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_scene_json(path: str | Path) -> "Scene":
    """
    Load scene from JSON file.

    Args:
        path: Input file path

    Returns:
        Scene instance
    """
    with open(path, "r") as f:
        data = json.load(f)
    return dict_to_scene(data)
