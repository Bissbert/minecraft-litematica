"""Block ID → RGB colour palette for preview rendering.

Covers ~50 common block IDs so basic structures render meaningfully.
Unknown blocks fall back to DEFAULT_COLOR (bright magenta).
"""

from __future__ import annotations

# RGB tuples — approximate top-face colours used in Minecraft's texture atlas.
BLOCK_PALETTE: dict[str, tuple[int, int, int]] = {
    # Air / void
    "minecraft:air": (135, 206, 235),
    "minecraft:cave_air": (135, 206, 235),
    "minecraft:void_air": (135, 206, 235),

    # Stone family
    "minecraft:stone": (125, 125, 125),
    "minecraft:cobblestone": (117, 117, 117),
    "minecraft:stone_bricks": (118, 118, 118),
    "minecraft:cracked_stone_bricks": (110, 110, 108),
    "minecraft:mossy_stone_bricks": (100, 118, 90),
    "minecraft:mossy_cobblestone": (105, 118, 90),
    "minecraft:smooth_stone": (139, 139, 139),
    "minecraft:polished_andesite": (132, 132, 132),
    "minecraft:andesite": (136, 136, 136),
    "minecraft:granite": (163, 114, 90),
    "minecraft:polished_granite": (163, 114, 90),
    "minecraft:diorite": (188, 188, 188),
    "minecraft:polished_diorite": (188, 188, 188),
    "minecraft:deepslate": (80, 80, 88),
    "minecraft:cobbled_deepslate": (80, 80, 88),

    # Dirt / grass / nature
    "minecraft:dirt": (134, 96, 67),
    "minecraft:coarse_dirt": (120, 86, 60),
    "minecraft:rooted_dirt": (130, 92, 65),
    "minecraft:grass_block": (91, 149, 51),
    "minecraft:podzol": (130, 100, 70),
    "minecraft:mycelium": (119, 107, 120),
    "minecraft:farmland": (111, 79, 48),
    "minecraft:moss_block": (91, 122, 64),
    "minecraft:mud": (84, 70, 68),

    # Sand / gravel / desert
    "minecraft:sand": (219, 207, 163),
    "minecraft:sandstone": (219, 201, 148),
    "minecraft:smooth_sandstone": (219, 201, 148),
    "minecraft:chiseled_sandstone": (215, 196, 139),
    "minecraft:cut_sandstone": (215, 196, 139),
    "minecraft:red_sand": (189, 102, 31),
    "minecraft:red_sandstone": (183, 95, 25),
    "minecraft:gravel": (146, 136, 130),

    # Wood — planks
    "minecraft:oak_planks": (162, 130, 78),
    "minecraft:spruce_planks": (114, 84, 48),
    "minecraft:birch_planks": (192, 175, 121),
    "minecraft:jungle_planks": (160, 115, 80),
    "minecraft:acacia_planks": (168, 90, 50),
    "minecraft:dark_oak_planks": (66, 43, 20),
    "minecraft:mangrove_planks": (116, 54, 43),
    "minecraft:cherry_planks": (228, 177, 175),
    "minecraft:bamboo_planks": (183, 164, 64),
    "minecraft:crimson_planks": (149, 66, 84),
    "minecraft:warped_planks": (43, 130, 130),

    # Wood — logs (top face)
    "minecraft:oak_log": (162, 130, 78),
    "minecraft:spruce_log": (114, 84, 48),
    "minecraft:birch_log": (192, 175, 121),
    "minecraft:jungle_log": (160, 115, 80),
    "minecraft:acacia_log": (168, 90, 50),
    "minecraft:dark_oak_log": (66, 43, 20),

    # Leaves
    "minecraft:oak_leaves": (58, 117, 37),
    "minecraft:spruce_leaves": (47, 95, 59),
    "minecraft:birch_leaves": (64, 118, 38),
    "minecraft:jungle_leaves": (44, 117, 26),
    "minecraft:acacia_leaves": (65, 120, 36),
    "minecraft:dark_oak_leaves": (58, 117, 37),
    "minecraft:azalea_leaves": (80, 122, 50),
    "minecraft:flowering_azalea_leaves": (95, 130, 60),
    "minecraft:cherry_leaves": (230, 155, 185),

    # Glass
    "minecraft:glass": (175, 215, 230),
    "minecraft:glass_pane": (175, 215, 230),
    "minecraft:tinted_glass": (80, 70, 85),

    # Wool / concrete — a selection
    "minecraft:white_wool": (233, 236, 236),
    "minecraft:orange_wool": (240, 118, 19),
    "minecraft:magenta_wool": (189, 68, 179),
    "minecraft:light_blue_wool": (58, 175, 217),
    "minecraft:yellow_wool": (248, 197, 39),
    "minecraft:lime_wool": (112, 185, 25),
    "minecraft:pink_wool": (237, 141, 172),
    "minecraft:gray_wool": (62, 68, 71),
    "minecraft:light_gray_wool": (142, 142, 134),
    "minecraft:cyan_wool": (21, 137, 145),
    "minecraft:purple_wool": (121, 42, 172),
    "minecraft:blue_wool": (53, 57, 157),
    "minecraft:brown_wool": (114, 71, 40),
    "minecraft:green_wool": (84, 109, 27),
    "minecraft:red_wool": (162, 38, 35),
    "minecraft:black_wool": (20, 21, 25),

    "minecraft:white_concrete": (207, 213, 214),
    "minecraft:light_gray_concrete": (125, 125, 115),
    "minecraft:gray_concrete": (54, 57, 61),
    "minecraft:black_concrete": (8, 10, 15),
    "minecraft:red_concrete": (142, 32, 32),
    "minecraft:orange_concrete": (224, 97, 0),
    "minecraft:yellow_concrete": (240, 175, 21),
    "minecraft:lime_concrete": (94, 169, 24),
    "minecraft:green_concrete": (73, 91, 36),
    "minecraft:cyan_concrete": (21, 119, 136),
    "minecraft:light_blue_concrete": (35, 137, 198),
    "minecraft:blue_concrete": (44, 46, 143),
    "minecraft:purple_concrete": (100, 31, 156),
    "minecraft:magenta_concrete": (169, 48, 159),
    "minecraft:pink_concrete": (213, 101, 142),
    "minecraft:brown_concrete": (96, 59, 31),

    # Terracotta
    "minecraft:terracotta": (152, 94, 67),
    "minecraft:white_terracotta": (209, 177, 161),
    "minecraft:orange_terracotta": (161, 83, 37),
    "minecraft:yellow_terracotta": (186, 133, 36),
    "minecraft:red_terracotta": (143, 61, 46),
    "minecraft:brown_terracotta": (77, 51, 35),

    # Ores & metals
    "minecraft:iron_ore": (136, 130, 127),
    "minecraft:gold_ore": (143, 140, 83),
    "minecraft:diamond_ore": (96, 167, 173),
    "minecraft:iron_block": (200, 200, 200),
    "minecraft:gold_block": (247, 210, 51),
    "minecraft:diamond_block": (99, 219, 213),
    "minecraft:emerald_block": (42, 180, 97),
    "minecraft:netherite_block": (64, 58, 60),
    "minecraft:copper_block": (196, 127, 89),

    # Functional blocks
    "minecraft:chest": (162, 130, 78),
    "minecraft:trapped_chest": (162, 113, 78),
    "minecraft:ender_chest": (38, 62, 74),
    "minecraft:hopper": (66, 66, 66),
    "minecraft:composter": (129, 95, 55),
    "minecraft:furnace": (125, 125, 125),
    "minecraft:blast_furnace": (111, 111, 111),
    "minecraft:smoker": (125, 110, 100),
    "minecraft:crafting_table": (162, 130, 78),
    "minecraft:barrel": (135, 100, 60),
    "minecraft:dispenser": (125, 125, 125),
    "minecraft:dropper": (125, 125, 125),
    "minecraft:observer": (90, 90, 90),
    "minecraft:piston": (162, 130, 78),
    "minecraft:sticky_piston": (97, 135, 60),

    # Light sources
    "minecraft:torch": (255, 213, 100),
    "minecraft:wall_torch": (255, 213, 100),
    "minecraft:soul_torch": (100, 220, 240),
    "minecraft:lantern": (255, 180, 60),
    "minecraft:soul_lantern": (60, 200, 230),
    "minecraft:glowstone": (255, 233, 132),
    "minecraft:sea_lantern": (172, 213, 195),
    "minecraft:shroomlight": (252, 178, 96),
    "minecraft:beacon": (146, 235, 240),
    "minecraft:redstone_torch": (255, 60, 30),
    "minecraft:jack_o_lantern": (232, 142, 22),

    # Water / lava
    "minecraft:water": (63, 118, 228),
    "minecraft:lava": (207, 95, 21),

    # Nether
    "minecraft:netherrack": (115, 48, 48),
    "minecraft:nether_bricks": (44, 21, 26),
    "minecraft:soul_sand": (82, 62, 51),
    "minecraft:soul_soil": (77, 60, 48),
    "minecraft:quartz_block": (235, 229, 222),
    "minecraft:smooth_quartz": (235, 229, 222),
    "minecraft:nether_quartz_ore": (124, 82, 78),
    "minecraft:crimson_nylium": (150, 50, 52),
    "minecraft:warped_nylium": (47, 103, 97),
    "minecraft:blackstone": (37, 33, 40),
    "minecraft:basalt": (76, 76, 84),
    "minecraft:magma_block": (150, 60, 14),

    # End
    "minecraft:end_stone": (220, 223, 157),
    "minecraft:end_stone_bricks": (215, 218, 150),
    "minecraft:purpur_block": (169, 125, 169),
    "minecraft:obsidian": (20, 17, 31),
    "minecraft:crying_obsidian": (35, 17, 68),

    # Misc nature
    "minecraft:cactus": (81, 122, 40),
    "minecraft:bamboo": (81, 122, 40),
    "minecraft:hay_block": (200, 183, 30),
    "minecraft:melon": (124, 170, 57),
    "minecraft:pumpkin": (198, 118, 24),
    "minecraft:snow_block": (240, 245, 255),
    "minecraft:ice": (145, 190, 240),
    "minecraft:packed_ice": (130, 175, 230),
    "minecraft:blue_ice": (116, 167, 240),

    # Rails / redstone
    "minecraft:rail": (150, 134, 110),
    "minecraft:powered_rail": (180, 155, 80),
    "minecraft:redstone_block": (180, 20, 10),
    "minecraft:redstone_wire": (180, 20, 10),
    "minecraft:lever": (130, 120, 100),
    "minecraft:stone_button": (125, 125, 125),
}

# Bright magenta for any block not in the palette, easy to spot.
DEFAULT_COLOR: tuple[int, int, int] = (200, 0, 200)


def color_for_block(block_id: str) -> tuple[int, int, int]:
    """Return the RGB colour for *block_id*, or DEFAULT_COLOR if unknown."""
    return BLOCK_PALETTE.get(block_id, DEFAULT_COLOR)
