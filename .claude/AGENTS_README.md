# Litematica Framework - Agent Architecture

This document describes the specialized agent system for Minecraft structure creation.

## Agent System Overview

The framework uses a **hierarchical agent architecture** with one orchestrator and 10 specialized architectural agents, plus 5 technical support agents.

## How to Use

### For Users

**Simply describe what you want to build** - the orchestrator will automatically route your request to the right specialist!

Examples:
- "Create a 5-tier Japanese pagoda" → Routes to `asian-architect`
- "Build a wizard tower with crystals" → Routes to `fantasy-architect`
- "Make a steampunk factory" → Routes to `industrial-architect`
- "Design a medieval castle with Asian-inspired roof" → Coordinates `medieval-architect` + `asian-architect`

### Orchestrator Agent

**minecraft-orchestrator** - Main entry point for ALL structure creation
- Analyzes your request to identify architectural style(s)
- Routes to appropriate specialist agent(s)
- Coordinates multi-style builds
- Handles unclear requests by asking clarifying questions

## Architectural Specialist Agents

Each specialist has deep expertise in a specific architectural style:

### 1. medieval-architect
**Expertise**: European medieval architecture (500-1500 CE)
- Castles, towers, fortresses, keeps
- German Fachwerk (timber-framed) houses
- Viking longhouses
- Stone masonry, defensive architecture
- Gothic and Romanesque styles

**Materials**: natural_stone, fortress_gray, wood_medieval, warm_roof, dark_castle

**Existing templates**: GermanFachwerkBuilder, VikingLonghouseBuilder, MedievalTowerBuilder

---

### 2. fantasy-architect
**Expertise**: Magical and fantasy structures
- Wizard towers, arcane spires
- Crystal sanctums, enchanted chambers
- Floating structures, impossible geometry
- Magical aesthetics and effects

**Materials**: crystal_spire, enchanted_tower, living_garden, gilded_palace

**Existing templates**: ArcaneSpiralTowerBuilder, EnchantedCrystalSanctumBuilder

---

### 3. asian-architect
**Expertise**: East Asian architecture
- Japanese pagodas (3-9 tiers)
- Chinese pavilions and palaces
- Buddhist/Shinto temples
- Traditional gardens
- Curved roofs, multi-tier construction

**Materials**: oriental_palace, gilded_palace, cherry_grove, mangrove_wetland

**Existing templates**: JapanesePagodaBuilder, ChinesePavilionBuilder

---

### 4. classical-architect
**Expertise**: Greek and Roman classical architecture
- Greek temples (Doric, Ionic, Corinthian)
- Roman buildings (Pantheon, Colosseum)
- Columns, arches, amphitheaters
- Aqueducts, basilicas, baths
- Mathematical proportions, symmetry

**Materials**: classical_marble, pristine_palace, ancient_ruins

---

### 5. modern-architect
**Expertise**: 20th-21st century contemporary
- Modernist/International Style
- Brutalist (raw concrete)
- Minimalist design
- Futuristic/sci-fi structures
- Glass and steel construction

**Materials**: modern_minimalist, sci_fi_lab, concrete

---

### 6. industrial-architect
**Expertise**: Industrial Revolution to modern factories
- Factories, warehouses, mills
- Steampunk workshops and airships
- Mechanical structures with gears
- Redstone contraption housing
- Copper piping, exposed machinery

**Materials**: industrial, steampunk_workshop, copper_patina, redstone_circuit

---

### 7. underwater-architect
**Expertise**: Aquatic and ocean structures
- Ocean monuments and sea temples
- Underwater bases and habitats
- Submarines and vessels
- Coral reef structures
- Atlantis-style cities

**Materials**: ocean_temple, coral_reef, prismarine variants

---

### 8. nether-architect
**Expertise**: Nether dimension structures
- Nether fortresses
- Bastion remnants (Piglin architecture)
- Infernal castles and temples
- Crimson/warped forest builds
- Lava-adjacent structures

**Materials**: nether_ruins, volcanic_obsidian, blackstone, basalt

---

### 9. end-architect
**Expertise**: End dimension structures
- End cities and towers
- Void/dimensional structures
- Chorus plant architecture
- Alien geometry
- Floating platforms

**Materials**: end_citadel, purpur, end_stone_bricks

---

### 10. desert-architect
**Expertise**: Arid biome structures
- Egyptian pyramids and temples
- Sandstone structures
- Mesa/badlands architecture (terracotta)
- Savanna outposts
- Middle Eastern adobe/palace

**Materials**: desert_sandstone, badlands_mesa, savanna_outpost

---

## Technical Support Agents

These agents handle non-architectural tasks:

### scene-composer
Composes scenes from multiple shapes, manages CSG operations, spatial planning, YAML files

### geometry-math
Pure mathematics - SDF formulas, rotation matrices, CSG operations

### shape-designer
Implements new geometric shapes, handles voxelization, shape registration

### texture-preset-designer
Creates material presets, selects block palettes, weight balancing

### litematica-expert
Handles litemapy API, block states, NBT format, export debugging

---

## Agent Selection Logic

The orchestrator uses keywords and context to route requests:

**Medieval keywords**: castle, tower, fortress, timber, viking, medieval, gothic
**Fantasy keywords**: wizard, magic, crystal, enchanted, floating, celestial
**Asian keywords**: pagoda, temple, pavilion, oriental, japanese, chinese
**Classical keywords**: greek, roman, column, temple, marble, amphitheater
**Modern keywords**: modern, contemporary, minimalist, skyscraper, futuristic, sci-fi
**Industrial keywords**: factory, steampunk, gears, pipes, warehouse, workshop
**Underwater keywords**: underwater, ocean, submarine, coral, atlantis, prismarine
**Nether keywords**: nether, infernal, fortress, bastion, lava, crimson, warped
**End keywords**: end, void, chorus, purpur, ender, dimensional
**Desert keywords**: desert, pyramid, sandstone, mesa, badlands, oasis

## Best Practices

### When Creating New Structures

1. **Let the orchestrator route** - Don't manually select agents unless you have specific needs
2. **Be descriptive** - "Japanese pagoda" is better than "tower"
3. **Specify style clearly** - "Medieval castle" vs "Fantasy castle" routes differently
4. **Mention key features** - "with crystals", "with copper pipes", "underwater"

### When Building Multi-Style Structures

The orchestrator can coordinate multiple specialists:
- "Medieval castle with Asian-inspired roof"
- "Steampunk underwater base"
- "Fantasy tower in the Nether"

### Direct Agent Use

You can bypass the orchestrator if you know exactly which agent you need:
- Use when you're already familiar with the system
- Saves one routing step
- Useful for iterative refinement

---

## File Organization

Agents follow the codebase structure with architectural specialists in a subfolder:

```
.claude/agents/
├── minecraft-orchestrator.md          # Main router
├── architecture/                      # Architectural style specialists
│   ├── medieval-architect.md          # → litematica/templates/medieval/
│   ├── fantasy-architect.md           # → litematica/templates/fantasy/
│   ├── asian-architect.md             # → litematica/templates/asian/
│   ├── classical-architect.md         # Future: templates/classical/
│   ├── modern-architect.md            # Future: templates/modern/
│   ├── industrial-architect.md        # Future: templates/industrial/
│   ├── underwater-architect.md        # Future: templates/underwater/
│   ├── nether-architect.md            # Future: templates/nether/
│   ├── end-architect.md               # Future: templates/end/
│   └── desert-architect.md            # Future: templates/desert/
├── scene-composer.md                  # Technical support
├── geometry-math.md                   # Technical support
├── shape-designer.md                  # Technical support
├── texture-preset-designer.md         # Technical support
└── litematica-expert.md               # Technical support
```

## Future Expansion

The agent system is designed to scale. To add a new architectural style:

1. **Create new category** in `litematica/templates/{new_style}/`
2. **Create new agent** `.claude/agents/{new-style}-architect.md`
3. **Update orchestrator** with new keywords and routing logic
4. **Update CLAUDE.md** to document the new style
5. **Create template builders** following established patterns

---

**Remember**: The agent system makes structure creation intuitive - just describe what you want, and the specialists handle the rest!
