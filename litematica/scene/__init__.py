"""
Scene composition system.

A Scene contains multiple SceneElements, each with a shape,
material, transform, and shell thickness. Scenes can be
serialized to YAML/JSON and exported to .litematic files.
"""

from .scene import Scene, SceneElement
from .serialization import (
    save_scene_yaml,
    load_scene_yaml,
    save_scene_json,
    load_scene_json,
)

__all__ = [
    "Scene",
    "SceneElement",
    "save_scene_yaml",
    "load_scene_yaml",
    "save_scene_json",
    "load_scene_json",
]
