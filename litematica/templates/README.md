# Templates

This package contains the `TemplateBuilder` base class and the `farms`
subpackage of functional farm generators. Architectural-style builders
have been removed — build custom structures directly against the
`Scene`, shape, and material APIs.

## Layout

- `base.py` — `TemplateBuilder` abstract class (implement `build() -> Scene`)
- `farms/` — Functional farm generators that write `.litematic` files
  directly via `litemapy` so they can emit precise block states
  (hopper facing, cactus age, composter level, etc.)

## Writing a new builder

```python
from litematica.templates.base import TemplateBuilder
from litematica.scene.scene import Scene

class MyBuilder(TemplateBuilder):
    def build(self) -> Scene:
        scene = Scene(name="My Structure", author="me")
        # ... add elements ...
        return scene
```
