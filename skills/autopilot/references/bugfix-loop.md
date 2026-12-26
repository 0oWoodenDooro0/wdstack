# Bugfix Loop (Autopilot Reference)

Bugfix branch of [`autopilot`](../SKILL.md). Runs `$HOME/.gemini/config/skills/diagnosing-bugs/SKILL.md` directly in the main session so diagnosis, repro, hypothesis verification, and regression-test fixing share one unbroken mental model—reserving subagents only for fresh-context code review, broad cross-module surveys, or `>10s` verification/push commands.

## Phase A: Diagnosis & Alignment (Main Session)

### 1. Build a Tight Red-Capable Feedback Loop
- Read `$HOME/.gemini/config/skills/diagnosing-bugs/SKILL.md` when the root cause is unknown or intermittent (skip it when the issue and code already pinpoint the seam and red repro).
- Locate the affected module/seam directly via `rg` and `read_file`. Dispatch a **Fast-tier** `research` child (`<coordinator-scratch>/bug-context.md`, `<= 80 lines`) **only** when the bug spans multiple unfamiliar modules or requires sifting through large logs/traces that would bloat main context.
- Identify and run the fastest **red-capable** repro path (unit/integration test, CLI, curl, or minimal harness per `diagnosing-bugs` Phase 1), verify it reproduces the user's exact symptom, and minimize it so every remaining element is load-bearing.
- **Hard gate**: If no red-capable repro can be built, stop and report what was tried to the user per `diagnosing-bugs` ("When you genuinely cannot build a loop"). Never guess a fix without a red signal.

### 2. Hypothesize & Confirm Root Cause
- From the minimized red repro and inspected code, formulate **3–5 ranked falsifiable hypotheses** (`"If <X>, then <Y>"`).
- Confirm with the user only if there is genuine product/domain ambiguity or a trade-off in how the bug should be fixed; otherwise proceed directly.
- Test the top hypotheses directly in the main session using targeted probes (`[DEBUG-<tag>]` logs or debugger/REPL, one variable at a time) until the root cause is confirmed with concrete `file:line` evidence.
- Determine whether a **correct seam** exists for a regression test and whether the fix is **Direct** (single slice, `<= 4` production files) or **Split** (multi-module or expand–contract).

## Phase B: Fix, Review, PR & Green CI

### 3. Implement Regression Test + Fix
- **Direct fix** (single slice, `<= 4` production files — route per `delegation-routing.md`: keep 1–2 spot edits and High-Risk/concurrency fixes inline; delegate well-specified multi-file slices and test updates sequentially to **Coding** tier, or **Standard** on retry):
  1. Read `$HOME/.gemini/config/skills/tdd/SKILL.md` (if not yet in context) and turn the minimized repro into a failing regression test at the **correct seam** (or explicitly document why no correct seam exists, flagging it for Stage 4 Retro).
  2. Apply the fix and watch the regression test turn green.
  3. Re-run the original un-minimized repro loop to confirm the symptom is gone.
  4. Remove all `[DEBUG-...]` instrumentation (`grep` check) and throwaway harnesses.
  5. Run formatting, fast static checks, and package-level tests covering all modified packages in one direct pre-commit command per `AGENTS.md` (following `t3-background-commands.md` with `schedule` if `>10s`), then commit with a semantic message stating the confirmed root cause (e.g. `fix: ... (#XX)`).
- **Split fix** (multi-module or expand–contract fix):
  - Hand off to `$HOME/.gemini/config/skills/ship/SKILL.md` (**Split Path**: `to-spec` → `to-tickets` → `implement-spec`), passing the confirmed root cause and repro context.

### 4. Mandatory Code Review Gate (Blocking)
- Read `$HOME/.gemini/config/skills/code-review/SKILL.md` and run it end-to-end (using the bug issue/repro + confirmed root cause as the spec), following its tiered reviewer mode and Step 5 **Remediation & Re-check Protocol** until zero **Hard Violations** and zero **Spec Missing/Divergences** remain.

### 5. Verify, Open PR & Wait for Green CI
- Run the repo's full pre-PR verification / CI-parity checks defined in `AGENTS.md` and `git push origin <branch>` once on `HEAD` directly in this thread (following `t3-background-commands.md` with `schedule` if `>10s`).
- Read `$HOME/.gemini/config/skills/pr/SKILL.md`, open the PR via `pull_request_create`, and explicitly include the **confirmed root-cause hypothesis** and **regression test seam** in the PR body so future debuggers learn from it.
- Wait for required remote CI checks to turn green per `ship/SKILL.md` Step 3 (`watch_pull_request(url: <pr-url>, until: "checks")`, remediating up to 2 rounds if CI fails, then `unwatch_pull_request`).
- Return to `autopilot` **Stage 3 (PR Merge — Risk-Gated)**.
