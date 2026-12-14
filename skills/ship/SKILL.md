---
name: ship
description: "Choose Direct vs Split (to-spec → to-tickets → implement-spec) path and execute through PR creation and green CI."
disable-model-invocation: true
---

# Ship

Assess scope, choose **Direct** or **Split**, and execute through green CI. Follow `default-coding-loop.md` (including its **Deadline/Wrap-up** escape hatch and **High-Risk / Irreversible** definition), `delegation-routing.md`, and `t3-background-commands.md`.

## Step 1: Assess Scope & Choose Path
If an issue/ticket is referenced, read `docs/agents/issue-tracker.md` (if present) and fetch it first.

- **Choose Split** if **any** holds:
  - 2+ independent vertical slices or cross-module work benefiting from parallel worktrees or blocking order.
  - Expand–contract refactor (callers/tests must migrate before retiring a legacy seam/schema).
  - Touches `> 5` substantive production files or exceeds one clean context window.
  - Referenced issue already has sub-tickets (jump straight to `implement-spec`).
- **Choose Direct** if it is a single cohesive vertical slice with clear scope and no worktree/expand–contract split needed.

State the chosen path and a 1–2 line rationale, then proceed immediately (pause only if requirements are genuinely ambiguous).

## Step 2: Execute Chosen Path
Batch-read only the skills needed for the chosen path (when delegating, pass child-only skills like `/home/user/.gemini/config/skills/tdd/SKILL.md` as pointers rather than reading them into the coordinator).

- **Direct Path (no extra hop to `implement/SKILL.md`)**:
  1. **TDD Inner Loop**:
     - **Default (Local Coding Delegate)**: Dispatch one **Coding**-tier `delegate_task` (`role: "implementation"`, `mode: "async"`, `isolation: "shared"`, per `delegation-routing.md`) with pointers to `/home/user/.gemini/config/skills/implement/references/implementer.md`, `/home/user/.gemini/config/skills/tdd/SKILL.md`, and `AGENTS.md`, plus a crisp brief (exact target files, seam/interface, acceptance criteria, and narrow test command). If `pi` blocks or fails verification, escalate **once** to cloud (`Standard` or main session inline) rather than looping local retries.
     - **Inline Exception (Main Session Only When)**: trivial 1–2 spot edit needing no multi-turn TDD loop (config/copy/tiny function tweak), localized bugfix right after diagnosis, or High-Risk/complex concurrency logic where local retry risk is high. Follow `/home/user/.gemini/config/skills/tdd/SKILL.md` and `AGENTS.md`, run narrow targeted tests during edits, do a quick `git diff` self-subtract pass (remove dead code, unused helpers, speculative abstractions), then run formatting + static checks + package tests in one command before committing with a semantic message referencing the ticket. Stop and escalate after **3 consecutive failed attempts** without new diagnostic progress.
  2. **Blocking Review Gate**: Apply **Tiered review** from `default-coding-loop.md` (inline self-check for Localized; full `/home/user/.gemini/config/skills/code-review/SKILL.md` through Step 5 for Substantive).
- **Split Path**:
  1. **Spec** (skip if published): `/home/user/.gemini/config/skills/to-spec/SKILL.md` → save to `<coordinator-scratch>/spec.md`.
  2. **Tickets** (skip if sub-tickets exist): `/home/user/.gemini/config/skills/to-tickets/SKILL.md` → append blocking edges to `<coordinator-scratch>/spec.md`.
  3. **Implement Spec**: `/home/user/.gemini/config/skills/implement-spec/SKILL.md` end-to-end.
- **Specialized Verification Hooks (before Step 3)**:
  - High-Risk pure state, financial, or permission logic → run `/home/user/.gemini/config/skills/verify-properties/SKILL.md` and cite its certainty level (`exhaustive` / `bounded` / `sampled`) in the Executive Review.
  - Browser-facing or browser-verifiable changes (web UI, browser extensions, DOM/CSS, client-side perf) → run `/home/user/.gemini/config/skills/ui-qa/SKILL.md` and cite concrete results with denominators in the PR body.

## Step 3: Push, Open PR & Wait for Green CI
*(Skip items 1–3 if the user explicitly asked not to open a PR.)*

1. **Push**: Run the repo's full pre-PR / CI-parity checks defined in `AGENTS.md` once on `HEAD` and push directly in this thread (never `--no-verify`). If `AGENTS.md` documents a pre-push hook running the full suite, chain formatting, CI-parity checks, and `git push` in one command so the suite runs once.
2. **Open PR**: Read `/home/user/.gemini/config/skills/pr/SKILL.md` for large/Split PRs; write a concise PR body (`Closes #<n>`, Summary, Changes, Verification) directly for small Direct PRs. Create via `pull_request_create` (or mark Draft ready via `pull_request_update(ready: true)` / `gh pr ready`).
3. **Wait for green CI**: Call `watch_pull_request(url, until: "checks")` and end the turn.
   - On failure: fix directly (`<= 3` files) or delegate a **Standard-tier** `delegate_task` (`isolation: "shared"`, escalate on retry), push, and keep watching. Cap at **2 rounds**; if still failing, `unwatch_pull_request` and escalate.
   - Once green: `unwatch_pull_request`.
4. **Executive Review (High-Risk or On-Request Only)**: Render `/home/user/.gemini/config/skills/ship/references/executive-review.md` only for High-Risk/Irreversible PRs or on user request; otherwise return PR URL, green CI status, and a concise Markdown summary.
