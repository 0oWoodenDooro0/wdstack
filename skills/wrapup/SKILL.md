---
name: wrapup
description: Deadline mode that freezes new features, hides unfinished surfaces, and verifies one clean end-to-end main path before handoff.
disable-model-invocation: true
---

# Wrap Up (Deadline Mode)

Working beats finished. By the deadline, one core path installs, builds, and runs cleanly from a fresh checkout; unfinished work is cleanly hidden or removed; `WRAPUP.md` states honestly what works, what was cut, and what remains.

**Hard guardrails**: no new features, no dependency upgrades, no destructive schema/data migrations, no production deploy, and leave unrelated uncommitted files untouched.

## 1. Pin Deadline, Branch & The One Path

1. Record the time budget from the user's message (default 60 minutes if unspecified; state the assumption).
2. Work on a dedicated branch (`wrapup/<slug>-<yyyymmdd>` or the active feature branch—never `main`/`master`).
3. Define **the one path** in one verb-led sentence (e.g., *"A user signs in, creates an invoice, and exports the PDF"*), derived from the user's brief, README, routes, and recent commits.

## 2. Inventory by Running, Not Reading

Start the project and exercise each visible feature and existing test suite. Classify every surface empirically:
- `works` — runs end-to-end as expected
- `half` — partially implemented or cosmetic-only
- `broken` — errors, crashes, or dead ends
- `not started` — placeholder or stub

## 3. Cut Plan

Hide or remove everything off the one path marked `half`, `broken`, or `not started` so users hit zero dead buttons, broken links, or empty pages:
- Prefer hiding behind a single feature flag or commented route so restoring later is trivial.
- Record every cut item and the exact toggle/file needed to re-enable it.

## 4. Make the One Path Work

Fix only blockers on the one path; stop as soon as it runs end-to-end cleanly (skip refactors and non-blocking polish).
- **Time-box rule**: if a fix would consume more than ~25% of remaining time—or if 50% of the deadline passes and the path is still broken—replace the broken segment with a **clearly labelled stub** (never an unlabelled fake) and document it in `WRAPUP.md`.

## 5. Verify From a Clean Checkout

1. Commit only your staged wrap-up files.
2. Verify from a clean detached worktree so hidden local state or untracked files cannot mask setup breaks:
   ```bash
   WRAP_TMP=$(mktemp -d)
   git worktree add --detach "$WRAP_TMP" HEAD
   ```
3. Inside `$WRAP_TMP`, run the documented install, build, and start commands, execute the one path end-to-end, and capture concrete evidence (command output or screenshots for UI).
4. Clean up immediately: `git worktree remove --force "$WRAP_TMP"` (never remove T3-managed worktrees). If verification fails, fix in Step 4, commit, and re-verify.

## 6. Write `WRAPUP.md` & Handoff

Write a concise `WRAPUP.md` at the repo root (or agreed docs location) with four sections:
- **Works**: the one path, exact run command, and observed verification evidence.
- **Cut**: each hidden/removed item and how to restore it.
- **Known Problems**: honest list from live runs (including any labelled stubs).
- **Left To Do**: prioritized next steps.

Commit `WRAPUP.md`, stop any dev servers you started, and reply concisely: works/partial status first, exact run command, what was cut, and known problems.

**Completion criterion**: Fresh detached checkout installs, builds, and executes the one path cleanly; unfinished surfaces are hidden with restore instructions; `WRAPUP.md` is committed; no background dev servers remain running.
