# Scene Serialization — API Reference

> **Diataxis type:** Reference

**Source:** `litematica/scene/serialization.py`

The serialization module converts `Scene` instances to and from plain Python
dictionaries, and then persists those dictionaries as YAML or JSON files. The module
is the only place that encodes the on-disk format; `Scene` itself delegates all I/O
here.

---

## Optional Dependency: PyYAML

```python
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
```

**Source:** `litematica/scene/serialization.py:16-19`

YAML support requires `pyyaml`. If it is absent, `save_scene_yaml` and
`load_scene_yaml` raise `ImportError` with an install instruction. JSON support
uses the standard library and is always available.

---

## Public API

### `scene_to_dict(scene)`

```python
def scene_to_dict(scene: Scene) -> Dict[str, Any]:
```

Converts a `Scene` to a JSON-serializable dictionary. This is the serialization
entry point called by both `save_scene_yaml` and `save_scene_json`.

**Source:** `litematica/scene/serialization.py:37-73`

**Output structure:**

```json
{
  "name": "My Build",
  "author": "Alice",
  "description": "",
  "seed": 42,
  "elements": [ ... ]
}
```

The `"elements"` list contains one entry per component, in the order they appear
in `scene.components`. Each entry takes one of two forms:

| Entry form | Trigger condition |
|---|---|
| Shape element dict (see `_element_to_dict`) | Component is a `ShapeComponent` |
| Registry dict (see `_registered_component_to_dict`) | Component type is in `COMPONENT_REGISTRY` |
| *Skipped with `UserWarning`* | Component type is neither |

**What gets persisted vs. dropped:**

| Component type | Outcome |
|---|---|
| `ShapeComponent` | Fully serialized: shape type+params, material name, transform, shell thickness |
| `ImportedRegionComponent` | **Dropped.** The `blocks` dict can contain millions of entries; serializing it to YAML is impractical. A `UserWarning` is emitted advising callers to re-stamp from the original `.litematic` file. |
| Any other registered component | Serialized via `dataclasses.asdict`; private fields (names beginning with `_`) are excluded. |
| Unregistered custom component | **Dropped with `UserWarning`.** |

**Example:**

```python
from litematica.scene.serialization import scene_to_dict

d = scene_to_dict(scene)
print(d["elements"][0]["shape"]["type"])  # e.g. "sphere"
```

---

### `dict_to_scene(data)`

```python
def dict_to_scene(data: Dict[str, Any]) -> Scene:
```

Reconstructs a `Scene` from a dictionary. The inverse of `scene_to_dict`.

**Source:** `litematica/scene/serialization.py:171-192`

For each entry in `data["elements"]`, `_dict_to_component` is called, which routes
to either the `COMPONENT_REGISTRY` path or the legacy `ShapeComponent` path.

```python
from litematica.scene.serialization import dict_to_scene
import json

with open("scene.json") as f:
    scene = dict_to_scene(json.load(f))
```

---

## Internal Helpers

### `_dict_to_component(data)`

```python
def _dict_to_component(data: Dict[str, Any]) -> Component | None:
```

**Source:** `litematica/scene/serialization.py:195-223`

Dispatch logic:

1. Read `data.get("type")`.
2. If the type key is present and exists in `COMPONENT_REGISTRY`, instantiate the
   registered class with the remaining keys as keyword arguments. List-valued
   `offset` fields are coerced to `tuple` before construction.
3. If `"shape"` and `"material"` keys are both present, treat as a legacy
   `ShapeComponent` entry and delegate to `_dict_to_element`.
4. Otherwise emit a `UserWarning` and return `None` (the caller skips `None`).

---

### `_dict_to_element(data)` / `_element_to_dict(element)`

```python
def _dict_to_element(data: Dict[str, Any]) -> ShapeComponent:
def _element_to_dict(element: ShapeComponent) -> Dict[str, Any]:
```

**Source:** `litematica/scene/serialization.py:112-127`, `litematica/scene/serialization.py:226-238`

`_element_to_dict` omits the `transform` key when the transform is identity
(`element.transform.is_identity()` returns `True`), keeping serialized files
compact for the common case.

`_dict_to_element` reconstructs `ShapeComponent` via `_dict_to_shape`,
`_dict_to_material`, and `_dict_to_transform`. Missing `transform` defaults to
`Transform.identity()`.

---

### `_shape_to_dict(shape)` / `_dict_to_shape(data)`

**Source:** `litematica/scene/serialization.py:129-151`, `litematica/scene/serialization.py:241-256`

`_shape_to_dict` calls `shape.to_dict()` if available. Otherwise it falls back to
reading `__dataclass_fields__` and building a dict with a `"type"` key set to
`shape.shape_name` (or the lowercased class name).

`_dict_to_shape` looks up `data["type"]` in `SHAPE_REGISTRY`. It calls
`shape_class.from_dict(data)` if available; otherwise it passes the remaining keys
as constructor kwargs. Raises `ValueError` for unknown type strings.

---

### `_material_to_dict(material)` / `_dict_to_material(data)`

**Source:** `litematica/scene/serialization.py:154-168`, `litematica/scene/serialization.py:259-281`

`_material_to_dict` returns:
- A plain `str` (the preset name) for `WeightedBlockMaterial` instances — the most
  common case, producing compact YAML.
- The result of `material.to_dict()` for custom materials that implement it.
- `{"type": "unknown"}` as a fallback (triggers a warning on reload).

`_dict_to_material` accepts either a `str` (looked up via `get_preset`) or a dict
with a `"type"` key:

| `"type"` value | Result |
|---|---|
| `"preset"` | `get_preset(data["name"])` |
| `"weighted"` | `WeightedBlockMaterial.from_dict(data)` |
| `"gradient"` | `GradientMaterial.from_dict(data)` |
| anything else | `get_preset("plain")` (silent fallback) |

---

### `_registered_component_to_dict(reg_name, component)`

```python
def _registered_component_to_dict(
    reg_name: str, component: Any
) -> Dict[str, Any] | None:
```

**Source:** `litematica/scene/serialization.py:76-109`

For `ImportedRegionComponent`, always returns `None` and emits a `UserWarning`.

For all other registered components, uses `dataclasses.asdict(component)`, then:
1. Drops keys whose names start with `_`.
2. Adds `"type": reg_name` to the result.

If `dataclasses.asdict` raises `TypeError` (e.g. the class is not a dataclass),
emits a `UserWarning` and returns `None`.

---

## File I/O Functions

### `save_scene_yaml(scene, path)` / `load_scene_yaml(path)`

```python
def save_scene_yaml(scene: Scene, path: str | Path) -> None:
def load_scene_yaml(path: str | Path) -> Scene:
```

**Source:** `litematica/scene/serialization.py:295-332`

`save_scene_yaml` calls `yaml.dump(scene_to_dict(scene), f, default_flow_style=False, sort_keys=False)`.
Key order in the output matches insertion order (Python 3.7+ dict).

`load_scene_yaml` uses `yaml.safe_load` — no arbitrary Python object deserialization.

Both raise `ImportError` if `pyyaml` is not installed.

---

### `save_scene_json(scene, path)` / `load_scene_json(path)`

```python
def save_scene_json(scene: Scene, path: str | Path) -> None:
def load_scene_json(path: str | Path) -> Scene:
```

**Source:** `litematica/scene/serialization.py:335-361`

`save_scene_json` calls `json.dump(..., indent=2)`. `load_scene_json` calls
`json.load` and passes the result to `dict_to_scene`.

No optional dependencies. JSON is always available.

---

## YAML Round-Trip — Complete Example

```python
from litematica.scene.scene import Scene
from litematica.shapes import Box
from litematica.materials import get_preset

# Build
scene = Scene(name="Storage Room", author="Bob", seed=1)
scene.add(Box(width=10, height=5, depth=8), get_preset("stone"), shell_thickness=1.0)

# Persist
scene.save_yaml("storage_room.yaml")

# Reload
scene2 = Scene.load_yaml("storage_room.yaml")
assert scene2.name == "Storage Room"
assert scene2.seed == 1
```

**Resulting YAML:**

```yaml
name: Storage Room
author: Bob
description: ''
seed: 1
elements:
- shape:
    type: box
    width: 10
    height: 5
    depth: 8
  material: stone
  shell_thickness: 1.0
```

---

## COMPONENT_REGISTRY Integration

The `COMPONENT_REGISTRY` dict (defined in `litematica/core/component.py:48`) maps
string names to `Component` subclasses. The `@register_component(name)` decorator
populates it at class definition time.

During serialization, `scene_to_dict` calls `get_component_registry_name(type(component))`
to check if a component is registered. During deserialization, `_dict_to_component`
checks `data.get("type") in COMPONENT_REGISTRY`.

Registered components at time of writing:

| Registry key | Class |
|---|---|
| `"imported_region"` | `ImportedRegionComponent` |
| `"stamp"` | `StampComponent` |

**Evidence:** `litematica/core/component.py:283`, `litematica/core/component.py:524`

**Note:** `ImportedRegionComponent` is registered but is explicitly **not**
round-trippable (its `blocks` payload is omitted). `StampComponent` is round-trippable
because it stores only a `path` string and scalar parameters.

---

## Gotchas

- **PyYAML not installed:** `save_yaml`/`load_yaml` raise `ImportError`. Use
  `save_json`/`load_json` as an always-available alternative.
- **`ImportedRegionComponent` is silently dropped on save.** If your scene includes
  imported regions and you serialize it, those components will not be present when you
  reload. Use `StampComponent` instead — it stores the file path and re-loads on
  `build()`.
- **Unregistered custom components are dropped with a warning.** Apply
  `@register_component("my_name")` to your `Component` subclass and ensure it is a
  `dataclass` for full round-trip support.
- **`offset` tuples vs lists:** JSON round-trips convert `tuple` to `list`.
  `_dict_to_component` handles this for the `offset` field specifically
  (`litematica/scene/serialization.py:210-212`). If your custom component has
  other tuple fields, add them to the coercion block.
