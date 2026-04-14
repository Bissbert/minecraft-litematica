"""Functional Minecraft farm generators.

Farms are built from reusable :class:`~litematica.core.component.Component`
building blocks that contribute full :class:`~litematica.core.types.BlockState`
(id + properties) through a multi-pass :class:`~litematica.core.component.BuildContext`.
Each farm orchestrator inherits from :class:`~litematica.templates.base.TemplateBuilder`
and returns a :class:`~litematica.scene.scene.Scene` which is then exported
via the standard pipeline.

Each farm module exposes a builder class and a CLI ``main()`` entry point
so it can be run either as ``python -m`` or imported programmatically.

Available farms:
    cactus_channel - Stepped east-cascade cactus bonemeal farm, two modes:
        * channel: single hopper chain along the east wall
        * split:   hopper chain split at mid-z, two composters → double chest
        Supports stacked multi-cactus layers that drain through a shared
        waterfall column into a single collection at the bottom.
"""

__all__ = ["cactus_channel"]


def __getattr__(name):  # pragma: no cover - simple lazy import
    if name == "cactus_channel":
        import importlib
        return importlib.import_module(f"{__name__}.cactus_channel")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
