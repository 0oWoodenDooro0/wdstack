---
name: ui-qa
description: Mechanical multi-viewport UI verification, extreme-data checks, and structured 3-pass visual polish.
disable-model-invocation: true
---

# UI QA & Polish

Verify rendered web UI mechanically across viewports, interactive states, and extreme data—catching layout breaks, missing states, and craft gaps that static code reading misses.

## Execution Mode (Code Mode First)

Avoid 20–40 turn-by-turn browser MCP calls across viewports and states. Prefer single-turn programmatic checks:

1. **Headless script batching (Default)**: Run the repo's Playwright suite or a single inline Playwright/Puppeteer/CDP script via `run_command` that walks the full viewport × state × extreme-data matrix in **one turn**, prints a compact structured JSON report (broken/weak counts with denominators, console/page/network errors, overflow/spill/touch-target details), and saves labeled PNG screenshots to `<scratch>/ui-qa/`. Then inspect the saved screenshots with `read_file`.
2. **Interactive shared browser (`preview_*`)**: Use T3 Code's deferred `preview_*` tools when interactive debugging or user-visible browser verification is requested (close tabs you open before finishing unless the user asked to keep them open).
3. **Deep Chrome DevTools MCP (On-Demand Only)**: `chrome-devtools` MCP is disabled globally to avoid 33 eager tool schemas per turn. Enable it per-project via `t3_mcp_server_update(projectId: "<projectId>", name: "chrome-devtools", server: { enabled: true })` only when you need deep CDP profiling (LCP traces, heap snapshots, CSS cascade inspection), referencing `/home/user/.gemini/config/plugins/chrome-devtools-plugin/skills/chrome-devtools/SKILL.md`. Because ACP binds MCP tools at session start, run the profiling in a fresh `delegate_task` child (or new thread) if this session lacks the tools, and disable `chrome-devtools` again when finished.

Mute browser audio in all modes.

## 1. Viewport & State Matrix

Inspect the running app (served URL, never `file://` for module-based pages) across representative breakpoints:

- **Core matrix**: narrow phone (`320x568` or `390x844`), phone landscape (`844x390`), tablet (`768x1024`), desktop (`1440x900`).
- **Interactive states**: walk real user flows (open modals/sheets, submit forms, toggle themes/tabs) rather than checking only the landing screen.
- **Awkward & extreme data**: seed or mock edge states before checking—empty state, loading state, error/offline state, very long names/strings, large numeric magnitudes (e.g., `1e12+`, decimals), and dense lists—checking narrowest phone viewports first.

## 2. Mechanical Audit (Broken vs Weak)

Run automated DOM/console checks on each viewport and state, and inspect actual screenshots:

- **Broken (Blocking — fix all)**:
  - Horizontal overflow (`scrollWidth > clientWidth`)
  - Clipped text or text spilling outside its chip/button/container (`spill`)
  - Stretched/blurry `<canvas>` or broken `<img>` (`naturalWidth === 0`)
  - Uncaught console errors, page errors, or failed network assets
  - Failed interaction step or blank screen
- **Weak (Fix or record a 1-line rationale)**:
  - Touch/tap targets smaller than `44x44px` on mobile viewports
  - Body/label text smaller than `12px` on phone viewports
  - Unintended overlap between sibling controls (within the active modal/layer)
  - Missing or misconfigured `<meta name="viewport">`

Always report counts with their denominators (e.g., `0 broken, 2 weak across 184 elements over 4 viewports × 3 states`), never bare `"looks good"` or `"0 broken"` without scope.

## 3. Three-Pass Visual Polish (When Polish Is In Scope)

When the user asks to polish UI (skip during quick regression QA), execute focused passes in order, capturing before/after counts per pass:

1. **Pass 1 — Structure**: hierarchy, spacing scale, typography scale, `DESIGN.md` token alignment (if present), clear single primary action per screen, and clean mobile navigation.
2. **Pass 2 — Craft**: replace placeholder boxes and emoji icons with consistent project icons/assets; ensure every interactive state looks intentional (`hover`, `active`, `focus-visible`, `disabled`, `loading`, `empty`, `error`); tighten copy clarity.
3. **Pass 3 — Moment & Propagate**: refine the signature interaction/transitions (consistent 150–300ms motion; avoid endless `transform` loops on clickable controls), then bring secondary screens up to the visual bar of the strongest screen.

If a fix requires major layout/design rework on a Google Stitch project, steer back to Stitch Web Canvas and re-sync via `stitch-ui` rather than micro-iterating CSS blind.

**Completion criterion**: Every checked viewport and state has `0 broken` findings (or remaining blockers explicitly listed with screenshots/errors), counts include denominators, and all temporary seeded data or dev servers are cleaned up.
