---
name: prompt-audit
description: "Audit all unstructured agent-facing text (AGENTS.md, CLAUDE.md, skills, cursor rules, coding standards, architecture/spec/ADR markdown docs), convert mechanically enforceable claims into executable code, types, lints, and tests, and run a pre-registered blinded ablation eval to prove what prose earns its context window. Use when asked to audit, slim, enforce, or empirically ablate agent prompts, rules, skills, or docs."
disable-model-invocation: true
---

# Prompt Audit (Enforce-First + Blinded Ablation)

Replace unstructured agent-facing prose with executable code, types, lints, and tests first, then prove empirically via a blinded ablation eval which remaining text actually earns its context window. Delete everything that fails the pre-registered prune rule, and turn recurring eval failure modes into lints or tests rather than new prose.

Track multi-step audit state, pre-registered protocols, blinded diffs, and scorecards in scratch files rather than `update_steps`. Keep global edits stack-agnostic.

## Phase 1: Inventory & Three-Way Classification

1. **Discover all unstructured agent-facing text**:
   - Scan project scope for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*`, `.github/copilot-instructions*`, `.claude/`, `.agents/`, `skills/`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `docs/agents/`, `docs/architecture/`, `docs/adr/`, and any recipes/spec markdown files. Record exact file count, byte size, and line count.
   - Distinguish human-facing user/deployment docs (e.g., `README.md`) from agent instructions—inventory them transparently, but do not delete human deployment docs unless they contain stale agent-only directives.
   - When global scope is requested, also inspect user-level rules, skills, hooks, and friction/transcript telemetry.
2. **Verify every claim against ground truth**:
   - Cross-check doc claims against source code, build manifests, CI workflows, git hooks, and existing lint/guardrail suites. Flag stale/contradictory prose, broken line links, and drifted schemas.
3. **Classify every claim into one of three buckets**:
   - **Restates code or types** → **Delete** (dead weight and drift risk).
   - **Mechanically enforceable** → **Enforce, then delete** (convert into a linter, static check, compiler/type invariant, module-boundary rule, or test).
   - **Irreducible judgment call** → **Candidate to keep** (only if concise AND survives Phase 3 ablation).

**Completion criterion**: Full byte-sized inventory and claim-level classification verified against live code and CI.

## Phase 2: Enforce First & Prepare Ablation Conditions

1. **Move enforceable rules into executable checks first**:
   - Implement every mechanically enforceable rule from Phase 1 in the repo's linter, build guardrail, type system, or test suite, and wire it into CI / pre-commit hooks. Make lint violation messages self-contained so they do not depend on deleted docs.
   - Fix any real codebase violations uncovered by the new checks, and add unit tests for those fixes.
   - Verify every new/strengthened lint rule against **negative fixtures** (proving each rule fails on synthetic violations) and run the repo's full check suite until green.
   - Commit this enforced base so all ablation conditions share identical executable code, types, tests, lints, and CI.
2. **Construct three clean sibling commits differing ONLY in the text under test**:
   - Branch all three directly off the common enforced base commit (never stack B on A or C on B, preventing git-history leakage):
     - **Condition A (`eval/cond-A`)**: Full current instructions, skills, and agent-facing docs.
     - **Condition B (`eval/cond-B`)**: Domain-only pruned instructions—dead/stale/restated docs deleted, root instructions shrunk, mechanically enforced prose removed, keeping only concise irreducible judgment calls and domain vocabulary/active decisions.
     - **Condition C (`eval/cond-C`)**: Minimal root instructions only (default branch, verification commands; 0 skills and 0 extra agent docs).
   - Verify all three commits pass the repo's mechanical lint suite cleanly.

**Completion criterion**: Enforced base green on full CI checks; sibling commits `A`, `B`, `C` differ strictly in unstructured text.

## Phase 3: Pre-Registered Blinded Ablation Eval

1. **Pre-register before launching any replicate** (write to a scratch protocol file):
   - **Tasks**: Pick 1–2 representative real tasks from distinct subsystems with stable external contracts (so hidden probe tests run cleanly regardless of internal naming choices) and realistic, neutral task prompts that never mention docs, evals, or conditions.
   - **Objective rubric (100 points per replicate)**:
     - **Automated gates & hidden probe/stress tests (60 pts)**: Build + lint + existing tests + replicate's own tests + deterministic black-box hidden probe suite testing edge cases, boundaries, and failure modes.
     - **Separate blinded judge model (40 pts)**: Correctness/edge-case safety, architecture/seam cleanliness, test quality/negative-boundary coverage, and domain naming/observability.
   - **Pre-registered binding prune rule**: Drop the larger text set unless its median score beats the smaller set by at least `+2.0` points (`median(A) >= median(B) + 2.0` and `>= median(C) + 2.0` to keep A; `median(B) >= median(C) + 2.0` to keep B over C; otherwise keep C). Record an explicit dead-file check for docs opened 0 times (noting module sampling scope for per-module ADRs).
2. **Run 3 fresh isolated replicates per condition** (`3 × 3 × N_tasks` runs):
   - Launch each replicate in a fresh isolated git worktree off its condition commit using the same worker model/settings and verbatim prompt; instruct each worker to commit on its worktree branch without pushing or opening a PR.
   - Run in bounded parallel waves (e.g., 3 concurrent workers) to avoid build/memory contention.
3. **Audit transcripts for leaks and actual doc opens**:
   - Read full tool activity for every replicate (paginating through all items).
   - Record which markdown files were **actually opened** (`status != "failed"`, separating real reads from `file does not exist` probes or `rg`/`find` path listings) versus merely sitting on disk or auto-injected in the system prompt.
   - Verify zero leaks (no reading parent worktrees, no `git log`/`git show` of sibling commits, no `.md` edits in diffs).
4. **Grade blinded artifacts only**:
   - Run the automated gates and hidden probe suite on every replicate commit in a clean detached evaluation worktree.
   - Generate diff packets stripped of commit/index SHAs, branch names, worktree paths, condition labels, and notes; randomly shuffle into opaque IDs (`S01..SN`) while storing the blinding key separately.
   - Grade the blinded diffs using a **separate higher-tier judge model** with zero parent history, requesting structured per-submission scores and a list of recurring failure modes.

**Completion criterion**: All replicates executed, transcripts audited with zero leaks, hidden probes scored, and blinded judge JSON collected.

## Phase 4: Prune, Convert Failure Modes & Report

1. **Apply the pre-registered prune rule**:
   - Unblind scores, compute per-task and overall medians/means, and apply the winning condition's doc set on the working branch.
   - Delete every file and prose section that failed the prune rule, and remove temporary `eval/cond-*` branches/worktrees.
2. **Turn recurring failure modes into code, lints, or tests—never new prose**:
   - For every failure mode recurring in `>= 2` replicates (especially gaps exposed in existing production code or lints), convert it into an executable lint rule, type constraint, production bugfix, or regression test.
3. **Final verification & report**:
   - Run the repo's full verification suite (`check` / tests / lints, plus container build if required by repo CI) on the final `HEAD`.
   - Deliver a concise report (with full inventory and raw tables in an artifact when large) covering:
     1. Inventory & classification (before/after byte counts).
     2. Executable lints/tests added and real codebase bugs caught.
     3. Unblinded scorecard (automated probes + blinded judge, per-task & overall medians) and binding prune decision.
     4. Transcript audit: which docs/skills were never opened, leak verification, and where extra text helped or hurt.
     5. Recurring failure modes converted into lints/tests (and any open module-sampling decisions).
