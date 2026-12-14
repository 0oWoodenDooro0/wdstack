---
name: implement
description: "Implement a single-slice spec or ticket with TDD (defaulting to local Coding delegate per delegation-routing.md), followed by a blocking review gate and full verification."
disable-model-invocation: true
---

# Implement

Implement a single-slice spec or ticket cleanly in one focused loop (no PR/push; use `$ship` when shipping a PR).

## 1. Plan & Scope
Fetch any referenced ticket from the issue tracker, state its title, and identify target files and collaborator seams. Ask only if ambiguous.

## 2. Implement (Inner TDD Loop)
- **Default (Local Coding Delegate)**: Dispatch one **Coding**-tier `delegate_task` (`role: "implementation"`, `mode: "async"`, `isolation: "shared"`, per `delegation-routing.md`; use `isolation: "worktree"` only when explicitly requested). Pass pointers to `/home/user/.gemini/config/skills/implement/references/implementer.md`, ticket/spec, `context-map.md` (if any), `/home/user/.gemini/config/skills/tdd/SKILL.md`, and `AGENTS.md`, plus exact target files, collaborator seams, acceptance criteria, and narrow test command. Escalate **once** to cloud (`Standard` or main session inline) if local Coding blocks or fails verification.
  - *Worktree merge (when `isolation: "worktree"` is used)*: `git merge <branch-or-sha>`. On conflict, inspect `git diff --name-only --diff-filter=U` and `grep -n -E "^(<<<<<<<|=======|>>>>>>>)" <file>`. Never run `git worktree remove` on T3-managed worktrees.
- **Inline Exception (Main Session Only When)**: trivial 1–2 spot edit needing no multi-turn TDD loop, localized post-diagnosis bugfix, or High-Risk/complex concurrency logic. Implement directly here per `/home/user/.gemini/config/skills/tdd/SKILL.md` and `AGENTS.md` (`red → green` vertical slices, consult `GLOSSARY.md` for new terms, run a quick `git diff` self-subtract pass to remove dead code/speculative abstractions before committing; defer structural refactoring to review), committing with a semantic message referencing the ticket.
- **Inline Test Loop & Retry Cap**: During inline edits, run narrow targeted tests per slice; before committing, run formatting + static checks + package-level tests in one direct command (`t3-background-commands.md` if `>10s`). If the same test/build fails **3 consecutive attempts** without new diagnostic progress, stop and escalate.

## 3. Review Gate (Blocking)
**Never declare done before this gate passes.** Apply the **Tiered review** thresholds from `/home/user/.gemini/config/rules/default-coding-loop.md` (inline self-check for Localized; full `/home/user/.gemini/config/skills/code-review/SKILL.md` end-to-end through Step 5 for Substantive).

## 4. Finalize & Report
1. Run the repo's full pre-PR / CI-parity checks defined in `AGENTS.md` **once** directly in this thread (`t3-background-commands.md` if `>10s`).
2. Report the final summary plus any remaining non-blocking Judgement Calls or Spec Divergences (with file/line).
