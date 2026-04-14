"""Demonstrate gradient materials via Python API."""

from litematica.shapes import Cylinder
from litematica.core.material import GradientMaterial
from litematica.materials.presets import get_preset
from litematica.scene.scene import SceneElement
from litematica.core.transform import Transform
import random

# Create materials
stone = get_preset("natural_stone")
lava = get_preset("volcanic_obsidian")

# Vertical gradient from stone (bottom) to lava (top)
gradient = GradientMaterial.vertical(
    material_a=stone,
    material_b=lava,
    start=-15.0,
    end=15.0
)

# Create shape
volcano_shape = Cylinder(radius=15.0, height=30.0)

# Create scene element with gradient material
volcano = SceneElement(
    name="volcano",
    shape=volcano_shape,
    material=gradient,
    shell_thickness=2.0,
    transform=Transform.identity()
)

# Voxelize with gradient
rng = random.Random(42)
blocks = list(volcano.voxelize(rng))

print(f"Generated {len(blocks)} blocks with gradient material")
print(f"Gradient transitions from {gradient.material_a.name} to {gradient.material_b.name}")
print(f"Along Y-axis from {gradient.start} to {gradient.end}")
