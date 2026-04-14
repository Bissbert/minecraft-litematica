"""D.4 — Tests for YAML/dict round-trip of registered components.

Verifies that StampComponent survives scene_to_dict → dict_to_scene
with all fields intact.  Also checks that ShapeComponent serialization
is unbroken by the changes.
"""

import warnings
import pytest

from litematica.core.component import (
    StampComponent,
    ImportedRegionComponent,
    COMPONENT_REGISTRY,
    register_component,
    get_component_registry_name,
)
from litematica.scene.scene import Scene
from litematica.scene.serialization import scene_to_dict, dict_to_scene
from litematica.shapes.box import Box
from litematica.materials.presets import get_preset


# ---------------------------------------------------------------------------
# Registry tests
# ---------------------------------------------------------------------------

def test_stamp_in_registry():
    assert "stamp" in COMPONENT_REGISTRY
    assert COMPONENT_REGISTRY["stamp"] is StampComponent


def test_imported_region_in_registry():
    assert "imported_region" in COMPONENT_REGISTRY
    assert COMPONENT_REGISTRY["imported_region"] is ImportedRegionComponent


def test_registry_reverse_lookup():
    assert get_component_registry_name(StampComponent) == "stamp"
    assert get_component_registry_name(ImportedRegionComponent) == "imported_region"


def test_duplicate_registration_raises():
    with pytest.raises(ValueError, match="already registered"):
        @register_component("stamp")
        class FakeStamp:
            pass


# ---------------------------------------------------------------------------
# StampComponent round-trip
# ---------------------------------------------------------------------------

def test_stamp_round_trip_via_dict():
    """scene_to_dict / dict_to_scene must round-trip a StampComponent."""
    scene = Scene(name="stamp_rt", author="tester")
    original = StampComponent("dummy_path.litematic", offset=(1, 2, 3), rotation=90)
    scene.add_component(original)

    d = scene_to_dict(scene)

    # Should appear in elements
    elements = d["elements"]
    assert len(elements) == 1
    elem = elements[0]
    assert elem["type"] == "stamp"
    assert elem["path"] == "dummy_path.litematic"
    assert elem["rotation"] == 90
    # offset may be serialized as list (asdict converts tuples to lists)
    assert list(elem["offset"]) == [1, 2, 3]

    # Reconstruct
    restored = dict_to_scene(d)
    assert len(restored.components) == 1
    comp = restored.components[0]
    assert isinstance(comp, StampComponent)
    assert comp.path == "dummy_path.litematic"
    assert comp.rotation == 90
    assert tuple(comp.offset) == (1, 2, 3)
    assert comp.mirror == original.mirror


def test_stamp_fields_equal_after_round_trip():
    """All StampComponent fields must be equal field-wise after round-trip."""
    original = StampComponent(
        path="some/path.litematic",
        offset=(5, 0, 10),
        rotation=180,
        mirror=True,
    )
    scene = Scene(name="fields_rt")
    scene.add_component(original)

    restored_scene = dict_to_scene(scene_to_dict(scene))
    restored = restored_scene.components[0]

    assert restored.path == original.path
    assert tuple(restored.offset) == tuple(original.offset)
    assert restored.rotation == original.rotation
    assert restored.mirror == original.mirror


# ---------------------------------------------------------------------------
# ImportedRegionComponent: must warn and skip (blocks too large)
# ---------------------------------------------------------------------------

def test_imported_region_skipped_with_warning():
    scene = Scene(name="imp_rt")
    comp = ImportedRegionComponent(
        blocks={(0, 0, 0): __import__("litematica.core.types", fromlist=["BlockState"]).BlockState("minecraft:stone")},
        offset=(0, 0, 0),
    )
    scene.add_component(comp)

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        d = scene_to_dict(scene)
        assert any("ImportedRegionComponent" in str(warning.message) for warning in w)

    # The element list should be empty (component was skipped)
    assert d["elements"] == []


# ---------------------------------------------------------------------------
# Existing ShapeComponent round-trip must still work
# ---------------------------------------------------------------------------

def test_shape_component_round_trip_still_works():
    from litematica.shapes.sphere import Sphere

    scene = Scene(name="shape_rt", author="me")
    scene.add(Sphere(5.0), get_preset("plain"))

    d = scene_to_dict(scene)
    assert len(d["elements"]) == 1
    elem = d["elements"][0]
    assert "shape" in elem
    assert "material" in elem

    restored = dict_to_scene(d)
    assert len(restored.components) == 1


def test_mixed_scene_round_trip():
    """Scene with both ShapeComponent and StampComponent serializes correctly."""
    from litematica.shapes.box import Box

    scene = Scene(name="mixed")
    scene.add(Box(3, 3, 3), get_preset("plain"))
    scene.add_component(StampComponent("path.litematic", offset=(10, 0, 0), rotation=0))

    d = scene_to_dict(scene)
    elements = d["elements"]
    assert len(elements) == 2

    # First should be the ShapeComponent dict
    assert "shape" in elements[0]
    # Second should be the StampComponent dict
    assert elements[1]["type"] == "stamp"

    restored = dict_to_scene(d)
    assert len(restored.components) == 2
    assert isinstance(restored.components[0], __import__("litematica.core.component", fromlist=["ShapeComponent"]).ShapeComponent)
    assert isinstance(restored.components[1], StampComponent)
