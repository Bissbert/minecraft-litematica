# Architectural Style Specialist Agents

This folder contains all specialized architectural agents, each focusing on a specific building style or dimension.

## Agent Organization

### Overworld Styles
- **medieval-architect.md** - European medieval (500-1500 CE): castles, towers, timber frames, Viking halls
- **fantasy-architect.md** - Magical structures: wizard towers, crystal sanctums, enchanted builds
- **asian-architect.md** - East Asian: Japanese pagodas, Chinese pavilions, temples
- **classical-architect.md** - Greek/Roman: temples, columns, amphitheaters, aqueducts
- **modern-architect.md** - Contemporary: minimalist, brutalist, sci-fi, glass & steel
- **industrial-architect.md** - Industrial: factories, steampunk, mechanical, copper/iron
- **underwater-architect.md** - Aquatic: ocean monuments, submarines, coral reefs

### Dimension-Specific
- **nether-architect.md** - Nether dimension: fortresses, bastions, infernal structures
- **end-architect.md** - End dimension: end cities, void structures, chorus gardens

### Biome-Specific
- **desert-architect.md** - Arid biomes: pyramids, sandstone temples, mesa dwellings, oases

## Usage

All architectural agents are accessed through the **minecraft-orchestrator** which routes requests based on style keywords.

### Direct Access
If you know which style you need, you can directly use:
```
@medieval-architect - for medieval structures
@fantasy-architect - for magical builds
@asian-architect - for Asian architecture
etc.
```

### Through Orchestrator (Recommended)
Simply describe what you want, and the orchestrator will route to the appropriate specialist:
- "Create a Japanese pagoda" → asian-architect
- "Build a steampunk factory" → industrial-architect
- "Design an underwater base" → underwater-architect

## Adding New Styles

To add a new architectural style:

1. **Create new agent file** in this folder: `{style}-architect.md`
2. **Follow the template** from existing agents:
   - Frontmatter with name, description, tools
   - "When to Use This Agent" section with ✅/❌ examples
   - Architectural expertise
   - Material palette
   - Design principles
   - Construction guidelines
   - Example workflows

3. **Update orchestrator** (`../minecraft-orchestrator.md`):
   - Add style to "Architectural Style Recognition" section
   - Add keywords for routing
   - Add to "Available Specialists" list

4. **Update documentation**:
   - Add to `../AGENTS_README.md`
   - Add to `../CLAUDE.md`

## Agent Standards

All architectural agents should:
- ✅ Use proactive language in description ("PROACTIVELY use when...")
- ✅ Include explicit tools field (scoped permissions)
- ✅ Have clear ✅/❌ usage examples
- ✅ Document material palettes specific to style
- ✅ Provide construction sequences and code examples
- ✅ Follow 2025 Claude Code best practices
- ✅ Be lightweight (<15k tokens preferred)

## Relationship to Codebase

Agents with existing template support map to codebase structure:
```
architecture/medieval-architect.md   → litematica/templates/medieval/
architecture/fantasy-architect.md    → litematica/templates/fantasy/
architecture/asian-architect.md      → litematica/templates/asian/
```

Future agents will guide creation of new template categories.
