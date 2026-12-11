---
name: to-tickets
description: Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the configured tracker (edges as text in one file per ticket locally, or native blocking links on a real tracker).
disable-model-invocation: true
---

# To Tickets

Break a plan, spec, or conversation into a set of **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it.

Publish using the issue tracker configured in `docs/agents/issue-tracker.md` (and triage labels in `docs/agents/triage-labels.md` if present). If `docs/agents/issue-tracker.md` is missing, ask the user directly where to publish instead of running `setup-matt-pocock-skills`.

## Process

### 1. Gather context

Work from whatever is already in the conversation context. If the user passes a reference (a spec path, an issue number or URL) as an argument, fetch it and read its full body and comments.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow, complete path through every layer (schema, API, UI, tests): vertical rather than a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first
- Slices introducing format whitelists, payload boundaries, size/rate limits, or range clamping (e.g. `coerceIn`, `min`/`max`) need explicit negative/rejection acceptance criteria (e.g. discarding oversized media, rejecting invalid MIME/extensions, out-of-range clamping, non-positive fallback) so boundary bugs are caught in TDD
- Slices with fallback, fail-open, or degraded operation paths need explicit acceptance criteria for observable degraded logging (e.g. structured log with `status = "DEGRADED"` or a warning naming the cause) so silent failures do not hide in production
- Seam-extraction slices replacing an existing constructor, overload, or switch need an acceptance criterion to retire the obsolete wrapper and migrate its existing tests in the same ticket (unless it is a wide expand–contract refactor) so parallel legacy paths do not accumulate

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately. Add a blocking edge when a ticket directly imports, extends, or modifies code or interfaces produced by the blocker—or when two slices would edit the same monolithic coordinator or test file without prior seam extraction; keep genuinely independent modules or collectors unblocked from each other so downstream execution can run them in parallel.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there.

### 4. Publish the tickets to the resolved tracker

Publish the drafted tickets directly without pausing for a pre-publish breakdown quiz (only pause to quiz the user if they explicitly asked to review the breakdown before publishing). **How** depends on the resolved tracker; the tickets are the same either way, only the shape of the blocking edges changes:

- **Local files** → write one file per ticket under `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first). Each file's "Blocked by" lists the numbers/titles it depends on. Use the per-ticket file template below: one ticket per file, never a single combined file.
- **A real issue tracker (GitHub, GitLab, Linear, …)** → publish one issue per ticket. When the tracker supports native blocking links (so ticket bodies omit `Blocked by` references), create all tickets in parallel (`&` + `wait`, using `--parent` when the source is an existing issue) and wire native `blocked_by` edges in a second parallel wave; otherwise publish in dependency order (blockers first) so each ticket's `Blocked by` line references real identifiers. Apply the `ready-for-agent` triage label (creating it if missing); the tickets are agent-grabbable by construction.

Present the published tickets (IDs/links, blocking graph, and what each delivers) in your reply so the user can merge, split, or re-edge afterward if needed. Also append the published ticket IDs, acceptance criteria, and blocking edges to `<coordinator-scratch>/spec.md` (creating it if absent) so `$implement-spec` can reuse the full task graph locally without re-fetching issues.

Work the **frontier**: any ticket whose blockers are all done. For a purely linear chain that means top to bottom.

Leave any parent issue open and unmodified.

<local-ticket-template>

# <NN>: <Ticket title>

**What to build:** the end-to-end behaviour this ticket makes work, from the user's perspective, not a layer-by-layer implementation list.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None (can start immediately)".

**Status:** ready-for-agent

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2 (including negative boundary tests / observable degraded fallback logging if applicable)

</local-ticket-template>

<issue-template>

## Parent

A reference to the parent issue on the tracker (if the source was an existing issue, otherwise omit this section).

## What to build

The end-to-end behaviour this ticket makes work, from the user's perspective, not layer-by-layer implementation.

## Acceptance criteria

- [ ] Criterion 1
- [ ] Criterion 2 (including negative boundary tests / observable degraded fallback logging if applicable)

## Blocked by

- A reference to each blocking ticket, or "None (can start immediately)". Omit this section when blockers were set as native edges.

</issue-template>

In either form, avoid specific file paths or code snippets: they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.
