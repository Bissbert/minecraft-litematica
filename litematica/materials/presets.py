"""
Texture presets as Material instances.

This module provides the same presets as the original textures.py,
but wrapped in WeightedBlockMaterial instances for use with the
framework's material system.
"""

from typing import Dict

from ..core.material import WeightedBlockMaterial

# ============================================================
# Preset Definitions
# ============================================================

_PRESET_DEFINITIONS = {
    "plain": {
        "description": "Plain cobblestone shell.",
        "blocks": [
            ("minecraft:cobblestone", 1.0),
        ],
    },
    "normal_city": {
        "description": "Clean stone / concrete city look.",
        "blocks": [
            ("minecraft:stone_bricks", 0.45),
            ("minecraft:stone", 0.25),
            ("minecraft:smooth_stone", 0.15),
            ("minecraft:andesite", 0.10),
            ("minecraft:polished_andesite", 0.05),
        ],
    },
    "eroded_city": {
        "description": "Weathered and worn down city texture.",
        "blocks": [
            ("minecraft:stone_bricks", 0.25),
            ("minecraft:cracked_stone_bricks", 0.25),
            ("minecraft:cobblestone", 0.20),
            ("minecraft:mossy_stone_bricks", 0.15),
            ("minecraft:mossy_cobblestone", 0.15),
        ],
    },
    "ruins": {
        "description": "Overgrown ruins, lots of mossy blocks.",
        "blocks": [
            ("minecraft:mossy_stone_bricks", 0.40),
            ("minecraft:mossy_cobblestone", 0.30),
            ("minecraft:cracked_stone_bricks", 0.15),
            ("minecraft:cobblestone", 0.10),
            ("minecraft:stone", 0.05),
        ],
    },
    "natural_green": {
        "description": "Natural stone with greenery and moss.",
        "blocks": [
            ("minecraft:moss_block", 0.30),
            ("minecraft:mossy_cobblestone", 0.25),
            ("minecraft:mossy_stone_bricks", 0.20),
            ("minecraft:stone", 0.15),
            ("minecraft:cobblestone", 0.10),
        ],
    },
    "industrial": {
        "description": "Industrial, metallic / concrete mix.",
        "blocks": [
            ("minecraft:iron_block", 0.20),
            ("minecraft:polished_andesite", 0.25),
            ("minecraft:smooth_stone", 0.25),
            ("minecraft:light_gray_concrete", 0.20),
            ("minecraft:stone_bricks", 0.10),
        ],
    },
    "desert_sandstone": {
        "description": "Warm desert sandstone palette.",
        "blocks": [
            ("minecraft:sandstone", 0.40),
            ("minecraft:smooth_sandstone", 0.25),
            ("minecraft:cut_sandstone", 0.15),
            ("minecraft:chiseled_sandstone", 0.10),
            ("minecraft:sand", 0.10),
        ],
    },
    "nether_ruins": {
        "description": "Dark and dangerous nether fortress ruins.",
        "blocks": [
            ("minecraft:nether_bricks", 0.30),
            ("minecraft:cracked_nether_bricks", 0.20),
            ("minecraft:red_nether_bricks", 0.20),
            ("minecraft:blackstone", 0.15),
            ("minecraft:polished_blackstone_bricks", 0.15),
        ],
    },
    "frozen_spire": {
        "description": "Cold, icy tower textures.",
        "blocks": [
            ("minecraft:packed_ice", 0.30),
            ("minecraft:blue_ice", 0.20),
            ("minecraft:snow_block", 0.25),
            ("minecraft:white_concrete", 0.15),
            ("minecraft:light_blue_concrete", 0.10),
        ],
    },
    "warm_roof": {
        "description": "Warm, clay and brick roof mix.",
        "blocks": [
            ("minecraft:bricks", 0.35),
            ("minecraft:terracotta", 0.25),
            ("minecraft:red_terracotta", 0.15),
            ("minecraft:red_concrete", 0.15),
            ("minecraft:granite", 0.10),
        ],
    },
    "dark_castle": {
        "description": "Heavy dark stone fortress feel.",
        "blocks": [
            ("minecraft:polished_blackstone_bricks", 0.35),
            ("minecraft:cracked_polished_blackstone_bricks", 0.20),
            ("minecraft:blackstone", 0.20),
            ("minecraft:stone_bricks", 0.15),
            ("minecraft:cracked_stone_bricks", 0.10),
        ],
    },
    "sci_fi_lab": {
        "description": "Clean, bright sci-fi lab interior.",
        "blocks": [
            ("minecraft:quartz_block", 0.30),
            ("minecraft:smooth_quartz", 0.25),
            ("minecraft:light_gray_concrete", 0.20),
            ("minecraft:cyan_concrete", 0.15),
            ("minecraft:sea_lantern", 0.10),
        ],
    },
    "wood_medieval": {
        "description": "Medieval wooden structures and beams.",
        "blocks": [
            ("minecraft:oak_planks", 0.40),
            ("minecraft:spruce_planks", 0.25),
            ("minecraft:dark_oak_log", 0.20),
            ("minecraft:stripped_oak_log", 0.15),
        ],
    },
    "ocean_temple": {
        "description": "Ocean monument aesthetic with prismarine and cyan tones.",
        "blocks": [
            ("minecraft:prismarine", 0.40),
            ("minecraft:dark_prismarine", 0.30),
            ("minecraft:prismarine_bricks", 0.25),
            ("minecraft:sea_lantern", 0.05),
        ],
    },
    "jungle_temple": {
        "description": "Overgrown jungle ruins with vibrant greens.",
        "blocks": [
            ("minecraft:mossy_cobblestone", 0.40),
            ("minecraft:chiseled_stone_bricks", 0.25),
            ("minecraft:jungle_planks", 0.25),
            ("minecraft:vine", 0.10),
        ],
    },
    "end_citadel": {
        "description": "End dimension citadel with purple tones and alien architecture.",
        "blocks": [
            ("minecraft:purpur_block", 0.35),
            ("minecraft:purpur_pillar", 0.25),
            ("minecraft:end_stone_bricks", 0.25),
            ("minecraft:end_stone", 0.10),
            ("minecraft:end_rod", 0.05),
        ],
    },
    "natural_stone": {
        "description": "Natural stone formations with varied gray tones and realistic cave texture.",
        "blocks": [
            ("minecraft:stone", 0.30),
            ("minecraft:andesite", 0.25),
            ("minecraft:cobblestone", 0.20),
            ("minecraft:diorite", 0.15),
            ("minecraft:granite", 0.10),
        ],
    },
    "deep_dark_sculk": {
        "description": "Deep Dark biome with sculk horror aesthetic and ancient city ruins.",
        "blocks": [
            ("minecraft:sculk", 0.35),
            ("minecraft:deepslate_bricks", 0.25),
            ("minecraft:sculk_vein", 0.20),
            ("minecraft:blackstone", 0.15),
            ("minecraft:deepslate", 0.05),
        ],
    },
    "crystal_spire": {
        "description": "Crystalline structures with amethyst geode aesthetic and purple crystal formations.",
        "blocks": [
            ("minecraft:amethyst_block", 0.35),
            ("minecraft:budding_amethyst", 0.25),
            ("minecraft:calcite", 0.20),
            ("minecraft:smooth_basalt", 0.15),
            ("minecraft:tuff", 0.05),
        ],
    },

    # ============================================================
    # BIOME-SPECIFIC PRESETS
    # ============================================================

    "swamp_murk": {
        "description": "Murky swamp with dark greens and muddy browns.",
        "blocks": [
            ("minecraft:mud_bricks", 0.30),
            ("minecraft:moss_block", 0.25),
            ("minecraft:mangrove_log", 0.20),
            ("minecraft:packed_mud", 0.15),
            ("minecraft:muddy_mangrove_roots", 0.10),
        ],
    },
    "savanna_outpost": {
        "description": "Dry savanna with acacia wood and red sand tones.",
        "blocks": [
            ("minecraft:acacia_planks", 0.35),
            ("minecraft:red_sandstone", 0.25),
            ("minecraft:terracotta", 0.20),
            ("minecraft:acacia_log", 0.15),
            ("minecraft:orange_terracotta", 0.05),
        ],
    },
    "badlands_mesa": {
        "description": "Colorful mesa with layered terracotta strata.",
        "blocks": [
            ("minecraft:red_terracotta", 0.25),
            ("minecraft:orange_terracotta", 0.25),
            ("minecraft:yellow_terracotta", 0.20),
            ("minecraft:brown_terracotta", 0.20),
            ("minecraft:white_terracotta", 0.10),
        ],
    },
    "mushroom_isle": {
        "description": "Fantastical mushroom island with mycelium and red tones.",
        "blocks": [
            ("minecraft:red_mushroom_block", 0.30),
            ("minecraft:brown_mushroom_block", 0.25),
            ("minecraft:mushroom_stem", 0.20),
            ("minecraft:mycelium", 0.15),
            ("minecraft:red_concrete", 0.10),
        ],
    },
    "cherry_grove": {
        "description": "Serene cherry blossom grove with pink and white tones.",
        "blocks": [
            ("minecraft:cherry_planks", 0.35),
            ("minecraft:pink_concrete", 0.25),
            ("minecraft:white_concrete", 0.20),
            ("minecraft:cherry_log", 0.15),
            ("minecraft:pink_terracotta", 0.05),
        ],
    },
    "mangrove_wetland": {
        "description": "Dense mangrove swamp with twisted roots and earthy tones.",
        "blocks": [
            ("minecraft:mangrove_planks", 0.30),
            ("minecraft:mangrove_roots", 0.25),
            ("minecraft:muddy_mangrove_roots", 0.20),
            ("minecraft:moss_block", 0.15),
            ("minecraft:mud_bricks", 0.10),
        ],
    },

    # ============================================================
    # STRUCTURAL THEME PRESETS
    # ============================================================

    "fortress_gray": {
        "description": "Imposing medieval fortress with heavy gray stonework.",
        "blocks": [
            ("minecraft:stone_bricks", 0.35),
            ("minecraft:chiseled_stone_bricks", 0.20),
            ("minecraft:cobblestone", 0.20),
            ("minecraft:andesite", 0.15),
            ("minecraft:polished_andesite", 0.10),
        ],
    },
    "modern_minimalist": {
        "description": "Contemporary architecture with clean concrete and glass.",
        "blocks": [
            ("minecraft:white_concrete", 0.35),
            ("minecraft:light_gray_concrete", 0.30),
            ("minecraft:gray_concrete", 0.20),
            ("minecraft:quartz_block", 0.10),
            ("minecraft:smooth_stone", 0.05),
        ],
    },
    "oriental_palace": {
        "description": "Asian-inspired architecture with rich wood and stone patterns.",
        "blocks": [
            ("minecraft:dark_oak_planks", 0.30),
            ("minecraft:red_nether_bricks", 0.25),
            ("minecraft:spruce_planks", 0.20),
            ("minecraft:chiseled_stone_bricks", 0.15),
            ("minecraft:gold_block", 0.10),
        ],
    },
    "classical_marble": {
        "description": "Ancient Greco-Roman architecture with pristine marble and columns.",
        "blocks": [
            ("minecraft:quartz_block", 0.35),
            ("minecraft:smooth_quartz", 0.25),
            ("minecraft:quartz_pillar", 0.20),
            ("minecraft:calcite", 0.15),
            ("minecraft:diorite", 0.05),
        ],
    },
    "steampunk_workshop": {
        "description": "Industrial Victorian with oxidized copper and iron mechanisms.",
        "blocks": [
            ("minecraft:exposed_copper", 0.30),
            ("minecraft:weathered_copper", 0.25),
            ("minecraft:iron_block", 0.20),
            ("minecraft:dark_oak_planks", 0.15),
            ("minecraft:oxidized_cut_copper", 0.10),
        ],
    },
    "enchanted_tower": {
        "description": "Magical fantasy spire with glowing enchanted elements.",
        "blocks": [
            ("minecraft:purpur_block", 0.30),
            ("minecraft:crying_obsidian", 0.20),
            ("minecraft:shroomlight", 0.15),
            ("minecraft:dark_prismarine", 0.20),
            ("minecraft:glowstone", 0.15),
        ],
    },

    # ============================================================
    # MATERIAL-FOCUSED PRESETS
    # ============================================================

    "copper_patina": {
        "description": "Weathered copper with beautiful green-blue oxidation.",
        "blocks": [
            ("minecraft:oxidized_copper", 0.35),
            ("minecraft:weathered_copper", 0.30),
            ("minecraft:oxidized_cut_copper", 0.20),
            ("minecraft:weathered_cut_copper", 0.10),
            ("minecraft:exposed_copper", 0.05),
        ],
    },
    "gilded_palace": {
        "description": "Opulent architecture with gold accents and rich materials.",
        "blocks": [
            ("minecraft:gold_block", 0.25),
            ("minecraft:quartz_block", 0.30),
            ("minecraft:yellow_terracotta", 0.20),
            ("minecraft:smooth_quartz", 0.15),
            ("minecraft:chiseled_quartz_block", 0.10),
        ],
    },
    "volcanic_obsidian": {
        "description": "Dark volcanic landscape with glassy obsidian and basalt.",
        "blocks": [
            ("minecraft:obsidian", 0.30),
            ("minecraft:basalt", 0.25),
            ("minecraft:smooth_basalt", 0.20),
            ("minecraft:polished_basalt", 0.15),
            ("minecraft:blackstone", 0.10),
        ],
    },
    "coral_reef": {
        "description": "Vibrant underwater reef with colorful coral blocks.",
        "blocks": [
            ("minecraft:tube_coral_block", 0.25),
            ("minecraft:brain_coral_block", 0.20),
            ("minecraft:fire_coral_block", 0.20),
            ("minecraft:horn_coral_block", 0.20),
            ("minecraft:bubble_coral_block", 0.15),
        ],
    },
    "redstone_circuit": {
        "description": "Technical redstone laboratory with mechanical components.",
        "blocks": [
            ("minecraft:redstone_block", 0.25),
            ("minecraft:iron_block", 0.25),
            ("minecraft:observer", 0.20),
            ("minecraft:stone_bricks", 0.20),
            ("minecraft:smooth_stone", 0.10),
        ],
    },
    "living_garden": {
        "description": "Lush organic structure overgrown with plants and flowers.",
        "blocks": [
            ("minecraft:moss_block", 0.30),
            ("minecraft:flowering_azalea_leaves", 0.25),
            ("minecraft:grass_block", 0.20),
            ("minecraft:oak_leaves", 0.15),
            ("minecraft:moss_carpet", 0.10),
        ],
    },

    # ============================================================
    # WEATHERING/AGE STATE PRESETS
    # ============================================================

    "ancient_ruins": {
        "description": "Heavily eroded ancient structure reclaimed by time.",
        "blocks": [
            ("minecraft:cracked_stone_bricks", 0.30),
            ("minecraft:mossy_stone_bricks", 0.25),
            ("minecraft:cobblestone", 0.20),
            ("minecraft:moss_block", 0.15),
            ("minecraft:cracked_deepslate_bricks", 0.10),
        ],
    },
    "pristine_palace": {
        "description": "Immaculate polished architecture with perfect maintenance.",
        "blocks": [
            ("minecraft:polished_diorite", 0.30),
            ("minecraft:smooth_quartz", 0.25),
            ("minecraft:polished_granite", 0.20),
            ("minecraft:polished_andesite", 0.15),
            ("minecraft:white_concrete", 0.10),
        ],
    },
}

# ============================================================
# Material Instances
# ============================================================

# Build WeightedBlockMaterial instances from definitions
PRESETS: Dict[str, WeightedBlockMaterial] = {}

for name, defn in _PRESET_DEFINITIONS.items():
    PRESETS[name] = WeightedBlockMaterial(
        name=name,
        description=defn["description"],
        blocks=defn["blocks"],
    )


def normalise_preset_name(name: str) -> str:
    """
    Normalise user input to the internal preset key.

    Args:
        name: User-provided preset name

    Returns:
        Normalised key (lowercase, underscores for spaces)
    """
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def get_preset(name: str) -> WeightedBlockMaterial:
    """
    Get a preset material by name.

    Args:
        name: Preset name (case-insensitive, spaces/dashes allowed)

    Returns:
        WeightedBlockMaterial instance

    Raises:
        KeyError: If preset not found
    """
    normalised = normalise_preset_name(name)

    if normalised not in PRESETS:
        available = ", ".join(sorted(PRESETS.keys()))
        raise KeyError(
            f"Unknown preset '{name}' (normalised: '{normalised}'). "
            f"Available presets: {available}"
        )

    return PRESETS[normalised]


def list_presets() -> None:
    """Print all presets and descriptions to stdout."""
    print("Available texturing presets:")
    for key in sorted(PRESETS.keys()):
        preset = PRESETS[key]
        print(f"  {key:18s} - {preset.description}")


# For backwards compatibility with original textures.py
TEXTURE_PRESETS = _PRESET_DEFINITIONS
