---
name: stitch-ui
description: Sync Google Stitch designs into DESIGN.md or implement UI screens via Stitch MCP. Use when referencing a Stitch project/screen, extracting or updating DESIGN.md, or translating Stitch designs into project components.
disable-model-invocation: true
---

# Stitch UI

Bridge Google Stitch (`stitch` MCP server) and the repository using `DESIGN.md` as the visual Single Source of Truth. Visual/layout iteration stays in Stitch Web Canvas; code architecture and state stay in the repo.

## Activation (Per-Project MCP)

`stitch` MCP is disabled globally (18 eager schemas / ~50 KB per turn) and kept stored in T3 Code's environment MCP config.
- Check whether `mcp_stitch_*` tools are already available in this session.
- If absent: enable it for this project only via `t3_mcp_server_update(projectId: "<projectId>", name: "stitch", server: { enabled: true })`. Because ACP binds MCP tools at session start, run the Stitch MCP queries in a fresh `delegate_task` child (or a new thread in that project) if this session still lacks `mcp_stitch_*`.

## Pick a branch

- **Sync design tokens / guidelines** → **Branch A (Sync `DESIGN.md`)**
- **Build or update a screen from Stitch** → **Branch B (Implement Screen)**

If the user gives a Stitch Project ID or Screen ID and asks to build UI directly, run Branch A first when `DESIGN.md` is missing or stale, then Branch B.

## Branch A: Sync `DESIGN.md`

1. Query the target Stitch project via Stitch MCP (list projects first if no ID was given) and inspect its design system / representative screens.
2. Write or update `DESIGN.md` at the repo root (or `.stitch/DESIGN.md` if `.stitch/` already exists) containing:
   - **YAML front matter**: `stitchProjectId`, `colors` (semantic roles + HEX), `typography` (font families, scale, weights), `spacing`, `radii`.
   - **Markdown body**: visual atmosphere/direction, color usage rules, typography hierarchy, component styling conventions (buttons, cards, inputs, navigation), and layout/responsive principles.
3. Keep `DESIGN.md` concise and semantic; omit raw HTML dumps.

**Completion criterion**: `DESIGN.md` exists, records `stitchProjectId`, and captures the project's active tokens and component conventions.

## Branch B: Implement Screen

1. Read `DESIGN.md` first (if present) so colors, typography, and component patterns stay consistent across screens.
2. Fetch the target screen's structure, assets, or screenshot via Stitch MCP. Save any temporary downloaded assets to scratch rather than committing raw exports unless needed by the app.
3. Translate the design into the repository's existing component library, styling system, and routing/state architecture. Adapt raw Stitch HTML/CSS into idiomatic project components rather than pasting verbatim markup.
4. For major visual or layout rework discovered during review, steer back to Stitch Web Canvas and re-sync instead of micro-iterating CSS in the terminal.
5. When visual/RWD verification or polish is requested after implementation, run `/home/user/.gemini/config/skills/ui-qa/SKILL.md`.

**Completion criterion**: Target UI is implemented with the repo's native components, matches `DESIGN.md` tokens and the Stitch screen hierarchy, and passes the project's verification checks.
