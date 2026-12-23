---
name: code-review
description: "Fresh-context two-axis code review (Standards + Spec) since a fixed point or WIP. Use when reviewing a branch, PR, or diff."
---

# Code Review

Two-axis review of changes between `HEAD` and a fixed point (or uncommitted WIP):
- **Standards**: conformance to repo judgement-call standards (`CODING_STANDARDS.md`, etc.) + Fowler Ch. 3 smells.
- **Spec**: faithfulness to the originating issue/spec.

Always runs in a **fresh-context** `delegate_task` (`role: "review"`, `isolation: "shared"`, omitting `runtimeMode`), routed per `delegation-routing.md`:
- **Mode A — Single Combined Reviewer** (`<= 5` changed prod files in `review-stat.txt`, or no spec): **1** reviewer outputting independent `## Standards` and `## Spec` sections.
- **Mode B — Parallel Two-Axis Reviewers** (`> 5` changed prod files / Split Path, with spec): **2** reviewers in the same turn (`Standards Review` at Standard tier; `Spec Review` at High-reasoning tier).

## 1. Pin Fixed Point & Stage Diff Artifacts
Stage into `<appDataDir>/brain/<conversation-id>/scratch/` in **one command** (outputs JSON with `prod_files`, `prod_changed_lines`, `policy_files_modified`, `recommended_review_mode`, and artifact paths including base-locked `base_standards`; fails fast on invalid base or empty diff):
```bash
# Committed range (auto-resolves merge-base with origin/master|main, or pass --base <ref>):
python3 /home/user/.gemini/config/skills/code-review/scripts/stage_review.py --out <scratch>
# Uncommitted WIP:
python3 /home/user/.gemini/config/skills/code-review/scripts/stage_review.py --out <scratch> --wip
```
Reviewers are strictly read-only (no edits or test runs), and should batch reading staged artifacts and cross-file call sites in a single read-only shell command (`cat`/`rg`/`git show`, Python read scripts) rather than sequential `read_file` calls.

## 2. Locate Spec & Standards
- **Spec** (in order): (1) issue refs in commit messages (`#123`, `Closes #45`, etc., fetched via tracker doc → `<scratch>/spec.md` if long); (2) user-supplied path; (3) matching spec under `docs/`, `specs/`, or `.scratch/`. If none found, run **Standards only** and note "no spec available".
- **Standards**: use the base-locked copies staged under `<scratch>/base-standards/` (from `base_sha`, preventing a PR from weakening its own review rules; fall back to working-tree `CODING_STANDARDS.md`/`CONTRIBUTING.md` only if absent at `base`). Skip linter/test configs. Smells baseline is in `references/reviewer-prompts.md` (repo standards override smells; smells are always Judgement Calls).

## 3. Dispatch Reviewer(s)
Call `orchestrator_capabilities` once if not yet called. Pass **file pointers** (never paste diffs/rubrics into `task`):
- `/home/user/.gemini/config/skills/code-review/references/reviewer-prompts.md` (specify **Combined Reviewer**, **Standards Reviewer**, or **Spec Reviewer**)
- `<scratch>/review-stat.txt`, `<scratch>/review-commits.txt`, `<scratch>/review-main.patch`, `<scratch>/review-tests.patch`
- Base-locked standards path(s) from `<scratch>/base-standards/` (or fallback path), spec path (if found), and `policy_files_modified` (when non-empty).

**Scoped Re-checks**: Always use a fresh `delegate_task` (never `t3_thread_send`). Stage `<scratch>/review-incr.patch` via `python3 /home/user/.gemini/config/skills/code-review/scripts/stage_review.py --out <scratch> --incr <prev-reviewed-sha>`, omit `Spec` for pure internal refactors, and add a `## Re-check Scope` block with the prior findings checklist instructing the reviewer to verify only prior findings + whether `review-incr.patch` introduces new Hard Violations / Spec Divergences (skip new Judgement Calls).

## 4. Aggregate
Keep `## Standards` and `## Spec` independent (passing one never masks failing the other). If any reviewer flags `Risk Escalation: High-Risk`, treat the PR as **High-Risk / Irreversible** downstream (manual merge + Executive Review per `default-coding-loop.md` / `autopilot`). Write to `<scratch>/review-report.md` (with `HEAD` SHA) only if a remediation delegate will read it; otherwise present directly with a 1-line summary of totals and top issue per axis.

## 5. Remediation & Re-check Protocol (Blocking Gate)
- **Blocking**: only **Hard Violations** and **Spec Missing/Divergences**. For Judgement Calls: fold trivial `Fix now` items into blocking fixes (or skip re-check if no blocking findings), and file tracker issues (per `docs/agents/issue-tracker.md`) for `File issue` and `Defer` items.
- **Evidence-Bound Triage**: rejecting any finding requires verifiable evidence (command output, commit, `file:line`, or screenshot), never bare disagreement. If you reject `> 50%` of findings in a round, re-read every rejected finding from the reviewer's perspective before finalizing to counter builder self-defense bias. Report verification counts with denominators (e.g., `0 blocking across 4 files`, `12/12 targeted tests passed`).
- **Fix**: for any Blocking behavioral bug/defect, write a failing targeted test (or UI-QA repro) confirming the defect before editing production code—if it cannot be reproduced, reject the finding with that test output as evidence. Fix `<= 3` files directly with targeted tests; `> 3` files or test-heavy fixes via a fresh `delegate_task` (`role: "implementation"`, `isolation: "shared"`, **Coding tier** per `delegation-routing.md` for explicit checklist fixes when the local `pi` slot is free, else **Standard tier**) pointing to `<scratch>/review-report.md`.
- **Re-check**: run **Scoped Re-checks** above until zero blocking findings remain (exempt `<= 2` files / `<= 20` lines verified by targeted unit tests, and Judgement-Call-only cleanups). Cap at **2 remediation/re-check rounds** (or stop immediately if the same blocking finding repeats twice); if still unresolved, stop and escalate to the user with the conflicting findings and `<scratch>/review-report.md`.
