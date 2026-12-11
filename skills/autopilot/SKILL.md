---
name: autopilot
description: "End-to-end delivery loop for features and bugfixes: align → ship (TDD + review + PR) → risk-gated merge → retro."
disable-model-invocation: true
---

# Autopilot

Orchestrate **Align → Ship → Merge → Retro** for a **Feature/Refactor** or **Bugfix** (follow `default-coding-loop.md`, `delegation-routing.md`, and `t3-background-commands.md`). Batch-read only the skills needed for the chosen mode; skip `update_steps`.

## Stage 0: Classify & Intake
- If an issue/ticket is referenced, read `docs/agents/issue-tracker.md` (if present), fetch via `read_issue`, and call `link_issue`.
- Work on a dedicated branch (`feat/<key>-<slug>` or `fix/<key>-<slug>`, or repo convention), never `main`/`master`.
- Declare mode (**Feature/Refactor**, **Bugfix**, or **Deadline/Wrap-up** per `default-coding-loop.md`), issue title, and branch. If **Deadline/Wrap-up**, run `/home/user/.gemini/config/skills/wrapup/SKILL.md` and stop; otherwise enter Stage 1.

## Stage 1: Align
- **Feature/Refactor**:
  - *Fast-path*: if the issue/brief is unambiguous with zero open product/API trade-offs, state a 1–2 line plan and jump to Stage 2.
  - *Otherwise*: run `/home/user/.gemini/config/skills/grill-with-docs/SKILL.md` (read `<= 5` known files directly; dispatch a Fast-tier survey only for broad/unfamiliar repos). Update `GLOSSARY.md`/`docs/adr/` if needed, summarize consensus, and wait for user confirmation (skip waiting if unattended).
- **Bugfix**: Read `/home/user/.gemini/config/skills/autopilot/references/bugfix-loop.md` and run **Phase A** directly in this session (tight red-capable repro loop + 3–5 falsifiable hypotheses + confirmed root cause; pause only if root cause is ambiguous or has a product/API trade-off).

## Stage 2: Ship
- **Feature/Refactor**: Execute `/home/user/.gemini/config/skills/ship/SKILL.md` end-to-end (handles specialized verification, push, PR, and green CI).
- **Bugfix**: Execute **Phase B** in `/home/user/.gemini/config/skills/autopilot/references/bugfix-loop.md` (for browser-facing bugs, run `/home/user/.gemini/config/skills/ui-qa/SKILL.md` before Phase B Step 5 and cite concrete results in the PR body).
- Ensure the PR is linked (`link_pull_request` if not created via `pull_request_create`) and all required remote CI checks are green on `HEAD`.

## Stage 3: PR Merge (Risk-Gated)
1. **Classify merge risk** per `default-coding-loop.md` (default to **High-Risk** when uncertain):
   - **High-Risk / Irreversible**: HTML Executive Review + manual merge only.
   - **All other PRs**: eligible for auto-merge once CI is green with zero blockers.
2. **Check live PR state** (`pull_request_read` with `["checks", "threads", "comments"]`, fallback `gh pr view`):
   - **CI pending**: `watch_pull_request(url, until: "checks")` for High-Risk or `until: "merged"` for auto-merge, then end turn to wait.
   - **CI failure / conflict / review comment**: fix directly (`<= 3` files) or delegate a **Standard-tier** `delegate_task` (`isolation: "shared"`, escalate on retry), push, and watch. Cap at **2 rounds**; if still failing, `unwatch_pull_request` and escalate.
   - **High-Risk (green CI, no conflicts)**: `unwatch_pull_request`, render `/home/user/.gemini/config/skills/ship/references/executive-review.md` (if not already rendered on `HEAD`), and hand off for manual review/merge—never auto-merge.
   - **Externally blocked** (`isDraft`, `REVIEW_REQUIRED`, `CHANGES_REQUESTED`): `unwatch_pull_request`, report PR link + exact blocker, and ask whether to run Stage 4 now or after merge.
   - **Non-High-Risk & ready**: merge via `pull_request_merge` (`method: "squash"`, fallback `"merge"`, or `gh pr merge --squash --delete-branch`; never `--admin`), close linked tracker issues if needed, and `unwatch_pull_request`.

## Stage 4: Retro & Process Refinement
- First, append any `Harness / Env Friction` reported by delegated implementers or reviewers during Stages 2–3 to `/home/user/.gemini/config/friction-log.md` (1 line each: `- YYYY-MM-DD | <project|global> | <category> | <friction & file/command>`).
- Skip full retro with a 1-line note for clean, localized fixes with zero friction (for minor repo-specific non-blocking friction, append 1 line to `docs/agents/friction-log.md`).
- Otherwise read `/home/user/.gemini/config/skills/retro/SKILL.md` (load `writing-for-agents/SKILL.md` only if editing a skill/rule):
  - Audit friction, **why a bug escaped** (for bugfixes), and **delegation health** (unnecessary children, over/under-tiering).
  - **Subtract-first gate**: before adding any global rule/skill line, check (a) can a repo linter/test/hook enforce it? (b) does it belong in repo `AGENTS.md`? (c) what stale/duplicate line can be deleted instead? (For quick session lessons without a full audit, Antigravity's `/learn` also works.)
  - Present ranked candidates under **(a) Repo Guardrails & Docs** and **(b) Global Skills & Rules** (`Apply now` vs `Defer`), apply approved items (repo edits via `default-coding-loop.md`, global edits directly in `/home/user/.gemini/config/`), file tracker issues for `Defer` items (per `docs/agents/issue-tracker.md`), log minor non-issue friction to `docs/agents/friction-log.md`, and nudge a `$retro` pass if `>= 5` open entries or `>= 2` repeats.
