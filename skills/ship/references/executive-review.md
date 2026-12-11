# Executive Review (HTML Checkpoint)

Replace raw diff reading with a scannable, decision-focused HTML page rendered inline via `html_preview` → `html_render`. Designed to protect human attention and surface **pushback** points while changes are still cheap to steer.

## When to Trigger

Fire **only** when the PR is **High-Risk / Irreversible** (financial/billing, auth/security, destructive migrations/external side effects), or when the user explicitly requests a visual review (skip for standard low-risk PRs and file-count-only holds; use a concise Markdown summary instead):

1. **70% Milestone (`implement-spec` Step 5, interactive runs only, opt-in / divergence only)**:
   - Trigger once when `>= 3` tickets exist and ~70% of tickets (or all trunk/core seam tickets before final wiring) are merged on the integration branch **and** a spec divergence, unplanned scope expansion, or high-risk trade-off surfaced (or the user requested a visual milestone).
   - Skip if the user explicitly requested an unattended run or if execution is clean and on-spec.
2. **Pre-Merge / Handoff (`ship` Step 3 & `autopilot` Stage 3)**:
   - **Mandatory** before handing off any **High-Risk / Irreversible** PR once required CI checks turn green.
   - Skip for routine low-risk PRs held solely for file count or branch protection.

## Content Contract

Write the HTML file to `<coordinator-scratch>/executive-review.html` (or pass inline HTML) containing **only** these five sections—omit raw diffs and line-by-line code dumps:

1. **Intent & Behavior Delta**: 1–2 sentence thesis + concise **Before → After** behavior comparison (or task-graph progress bar for the 70% Milestone).
2. **Risk & Blast Radius**: Explicit badge (`Low-Risk` vs `High-Risk / Irreversible`), affected domains, reversibility/rollback note, and (for PRs) CI + merge readiness state.
3. **Architecture & Seam Map**: Grouped view of touched modules/seams (`module → responsibility change + file count`) and any public signature, schema, or contract changes.
4. **Verification & Review Gate**: Two-axis `code-review` verdict (`Standards` + `Spec`), automated check summary, and a compact list of remaining `Defer` / `File issue` Judgement Calls.
5. **Pushback & Decision Points**: Concrete trade-offs, assumptions, or edge cases where the human may want to push back—or an explicit `"No open trade-offs"` badge when clean.

## Rendering Rules (T3 Code `html_preview` → `html_render`)

1. **Layout & Theme**:
   - Leave `html`, `body`, and the outermost wrapper with **no** background color, outer card, border, banner title, or side padding; avoid `vh` units and `height: 100%` on `html`/`body`.
   - Use fluid widths (`width: 100%`, responsive CSS grid with `repeat(auto-fit, minmax(220px, 1fr))`) so the page fits both desktop (`728px`) and mobile (`~360px`).
   - Give inner cards `16px` padding, `var(--radius)` corners, and `1px solid var(--border)` on `var(--card)`.
   - Use only T3 theme variables (`--foreground`, `--muted-foreground`, `--card`, `--secondary`, `--border`, `--accent`, `--accent-surface`, `--warning`, `--warning-surface`, `--destructive`, `--destructive-surface`, `--success`, `--info`, `--code-background`, `--radius`, `--font-sans`, `--font-mono`)—no hardcoded hex colors.
2. **Verify then Render**:
   - Call `html_preview(path: "<coordinator-scratch>/executive-review.html", width: 728, appearance: "dark")` first to inspect layout, console errors, and exact `contentHeight`.
   - Fix any overflow or console error, then call `html_render(title: "<short review title>", height: <contentHeight>, path: "<coordinator-scratch>/executive-review.html")` (clamped to `80..2000`).
   - Do not restate the rendered page's contents in the text reply; keep the accompanying text to the PR link, next action, or pushback question.

**Completion criterion**: `html_preview` passes cleanly with zero console errors, and `html_render` displays the inline Executive Review page.
