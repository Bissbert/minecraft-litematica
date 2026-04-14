# Templates — API Reference

> **Diataxis:** Reference + How-to

## Overview

The `litematica.templates` package provides parametric structure generators. Each generator is a class that inherits from `TemplateBuilder` and implements a single required method: `build()`, which returns a fully assembled `Scene`.

The template tree mirrors Minecraft's biome and architectural families:

```
litematica/templates/
    base.py           — TemplateBuilder ABC
    farms/            — Functional farm generators (cactus, etc.)
    medieval/         — Timber frame, towers, Viking halls
    fantasy/          — Arcane towers, crystal sanctums
    asian/            — Pagodas, pavilions
    classical/        — Greek/Roman (agent-ready)
    modern/           — Contemporary, sci-fi (agent-ready)
    industrial/       — Steampunk, factories (agent-ready)
    underwater/       — Ocean structures (agent-ready)
    nether/           — Nether fortresses (agent-ready)
    end/              — End cities (agent-ready)
    desert/           — Pyramids, sandstone temples (agent-ready)
```

---

## `TemplateBuilder` Contract

```python
# litematica/templates/base.py:1-21
from abc import ABC, abstractmethod
from litematica.scene.scene import Scene

class TemplateBuilder(ABC):
    """Abstract base for parametric structure templates."""

    @abstractmethod
    def build(self) -> Scene:
        """Generate complete structure as Scene.

        Returns:
            Scene: Complete structure ready for export to .litematic format.
        """
        ...
```

Source: `litematica/templates/base.py:6-21`

### Obligations

- `__init__` — accepts all structural parameters (dimensions, mode, style flags). No side effects during init; it is safe to inspect attributes without calling `build()`.
- `build()` — must return a `Scene` object. May be called multiple times; each call should produce an independent `Scene`.
- Builders should not touch `litemapy` directly — all block placement goes through the `Component` / `BuildContext` pipeline.

---

## Authoring a New Template Builder

> **Diataxis:** How-to

### 1. Choose or create a category directory

Place the file under `litematica/templates/{category}/`. Add an `__init__.py` that re-exports the builder class if one does not exist.

### 2. Subclass `TemplateBuilder`

```python
# litematica/templates/my_category/my_builder.py
from litematica.templates.base import TemplateBuilder
from litematica.scene.scene import Scene
from litematica.core.component import FunctionComponent, BuildContext

class MyStructureBuilder(TemplateBuilder):
    def __init__(self, width: int = 16, height: int = 12) -> None:
        if width < 4:
            raise ValueError(f"width must be >= 4, got {width}")
        self.width = width
        self.height = height

    def build(self) -> Scene:
        scene = Scene(
            name="my_structure",
            author="MyBuilder",
            description=f"Example structure {self.width}x{self.height}",
        )
        scene.add_component(
            FunctionComponent(self._place_floor, name="floor")
        )
        return scene

    def _place_floor(self, ctx: BuildContext) -> None:
        from litematica.core.types import BlockState
        block = BlockState("minecraft:stone_bricks")
        for x in range(self.width):
            for z in range(self.width):
                ctx.set((x, 0, z), block)
```

### 3. Register in `__init__.py` files

Add to `litematica/templates/my_category/__init__.py`:
```python
from .my_builder import MyStructureBuilder
__all__ = ["MyStructureBuilder"]
```

Optionally add a lazy-import entry to `litematica/templates/__init__.py` following the pattern in `litematica/templates/farms/__init__.py`.

### 4. Expose a `save()` helper and CLI `main()` (optional)

Follow the pattern in `litematica/templates/farms/cactus_channel.py:341-403`. `save()` calls `build()` then `scene.save_litematic(path)`. `main()` uses `argparse`.

### 5. Write an integration test

```python
# tests/integration/test_my_category.py
from litematica.templates.my_category.my_builder import MyStructureBuilder

def test_my_structure_builds():
    builder = MyStructureBuilder(width=8, height=6)
    scene = builder.build()
    assert scene is not None
```

---

## Multi-pass Builds

Templates that require connection-aware blocks (glass panes, fences, signs) should use components that declare `passes = (0, 1)`. The `Scene` build loop runs all components for pass 0 before any component's pass 1, so pass-1 code sees the complete structural layer.

See `GlassPaneCheckerboard` in [`cactus_components.md`](cactus_components.md) for a worked example.

---

## Available Farm Templates

- `CactusFarm` — stepped east-cascade cactus bonemeal farm (channel and split modes). Full documentation in [`farms.md`](farms.md) and [`cactus_components.md`](cactus_components.md).

---

## Cross-references

- `Component` and `BuildContext` — see [`docs/api/core/component.md`](../core/component.md)
- `Scene` assembly and export — see [`docs/api/scene/scene.md`](../scene/scene.md)
- Farm template deep-dive — see [`farms.md`](farms.md)
- Cactus component reference — see [`cactus_components.md`](cactus_components.md)
