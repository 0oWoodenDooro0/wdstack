---
name: prompt-audit
description: "Audit agent instructions and Antigravity/T3 harness setup, move enforceable rules into code, hooks, and CI, and optionally prove remaining prose via blinded ablation."
disable-model-invocation: true
---

# Prompt Audit (Setup-First + Optional Blinded Ablation)

Modern agent best practices live in the **setup** (model tier, harness hooks, environment, CI), not in bloated prose. Move mechanically enforceable rules and irreversible-action boundaries out of unstructured text first, prune over-steering sediment (especially after major model upgrades), and run a blinded ablation eval when empirical proof is needed for remaining judgment prose.

Track multi-step state, gap tables, pre-registered protocols, blinded diffs, and scorecards in scratch files rather than `update_steps`. Keep global edits stack-agnostic.

## Modes

Choose the mode that fits the request:

- **Setup & Prose Audit (default)**: Repo onboarding, hardening for long-running/delegated sessions, or post-model-upgrade cleanup. Run **Phases 1 → 2 → 4**, using [`SETUP-ENFORCEMENT.md`](SETUP-ENFORCEMENT.md).
- **Full Blinded Ablation**: Requested empirical ablation or disputed judgment prose that needs score-backed pruning. Run **Phases 1 → 2 → 3 → 4**, using both [`SETUP-ENFORCEMENT.md`](SETUP-ENFORCEMENT.md) and [`ABLATION-PROTOCOL.md`](ABLATION-PROTOCOL.md).

## Phase 1: Inventory, Hard-Rule Triage & Setup Gap Scan

Read [`SETUP-ENFORCEMENT.md`](SETUP-ENFORCEMENT.md) before classifying hard rules or auditing harness config.

1. **Discover prose and setup (transcript-safe)**:
   - Scan agent-facing text: `AGENTS.md`, `GEMINI.md`, `.agents/`, `skills/`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `docs/agents/`, `docs/architecture/`, `docs/adr/`, and recipes/spec markdown (plus any legacy tool instruction files like `.cursorrules` or `.github/copilot-instructions*` if present in the repo). Record exact file count, byte size, and line count.
   - Inventory human-facing docs (`README.md`) transparently without deleting deployment/user docs unless they contain stale agent-only directives. In global scope, also inspect `~/.gemini/config/{rules,skills,hooks,hooks.json}` and friction/transcript telemetry.
   - Scan setup layers: Antigravity hooks (`~/.gemini/config/hooks.json`, `hooks/`), git hooks (`.githooks/`), check scripts (`scripts/check.sh` or build scripts), CI workflows, `CODEOWNERS`, default-branch protection (read-only via `gh`), and ignored secret paths (`git ls-files --others --ignored --exclude-standard --directory`).
   - Keep secrets out of transcripts: leave `.env*`, credential stores, SSH keys, and secret files closed; inspect local settings (`~/.t3/userdata/settings.json`, etc.) keys and counts via `jq` only.
2. **Verify claims against ground truth**:
   - Cross-check doc claims against source code, build manifests, CI workflows, git hooks, and lint/guardrail suites. Flag stale/contradictory prose, broken links, and drifted schemas.
3. **Classify every prose claim and hard rule (`never`, `always`, `must`, `don't`)**:
   - **Code restatement or model no-op → Delete**: folder/stack tours, effort prompts ("think hard", "be thorough" — handled by `thought_level` / model tier), stale workarounds for older models.
   - **Routine procedure in always-loaded root doc → Move to skill or Delete**: let the model choose routine steps from the goal; move genuine multi-step procedures (e.g., release, app verification) into on-demand skills.
   - **Irreversible action or secret boundary** (*"if wrong once, can you take it back?"*) → **Enforce in harness/environment, then delete prose**: `PreToolUse` safety hooks, `.githooks/pre-commit`, isolated test environments, and branch protection. Flag skill-local or delegate-local rules so they stay scoped rather than becoming global blocks.
   - **Mechanically checkable invariant** (formatting, lints, types, module boundaries, running checks before stop) → **Enforce in code, `PostToolUse`/`Stop` hooks, or CI, then delete prose**.
   - **Irreducible judgment call → Candidate to keep**: remove all-caps emphasis (`IMPORTANT`, `MUST`, `NEVER`) that causes over-application; rewrite as a plain sentence **stating why** so the model sees where the rule does *not* apply. Keep at most one plain sentence alongside a harness hook only when delegates or providers that do not run Antigravity hooks (e.g., `pi` or remote workers) need visibility into the boundary.
4. **Gap table & approval gate**:
   - Present one compact table of prose findings and setup gaps (`exists` / `missing` / `N/A`), highlighting the **top 3 riskiest gaps**.
   - Ask only what cannot be discovered from the repo (one concise batch with best guesses: irreversible commands, risky paths, reviewer setup, whether merges/comments trigger deploys) and agree on what to fix vs skip before editing. A small setup the user understands beats a complete one.

**Completion criterion**: Byte-sized inventory, ground-truth-verified classification of every claim and hard rule, risk-ranked setup gap table, and agreed edit scope.

## Phase 2: Enforce First (Code, Harness, Boundaries & Checks)

Follow [`SETUP-ENFORCEMENT.md`](SETUP-ENFORCEMENT.md) for concrete Antigravity hook schemas, anti-tampering patterns, and cross-surface parity checks.

1. **Code, lints & hard-to-fool checks**:
   - Implement mechanically enforceable rules in the repo's linter, type system, build guardrails, or test suite (preferring end-to-end, property, and differential checks over easily-fooled unit tests alone). Make lint error messages self-contained so they do not depend on deleted docs.
   - Fix real codebase violations uncovered by new checks and add regression tests.
   - Consolidate fast mandatory checks (e.g., `<= 2 min`) into a fresh-clone-safe check command or `scripts/check.sh` wired into CI, leaving slow suites to CI without skippable job conditions or PR deploy secrets.
2. **Harness hooks, boundaries, anti-tampering & review standards**:
   - Wire fast syntax/lint checks into `PostToolUse` hooks and mandatory turn-end checks into `Stop` hooks (survives compaction; bounded retries; structured JSON decision).
   - Add `PreToolUse` safety rules and `.githooks/pre-commit` guards for ignored secret files and irreversible commands (force-push, destructive git resets/cleans, merge, publish, deploy, data deletion).
   - Protect what decides "pass" (`.github/CODEOWNERS`, `PreToolUse` edit guards covering acceptance tests, hooks, check scripts, and `CODING_STANDARDS.md`, plus branch-protection steps for the user). **Apply edit guards last** in one edit so they do not block earlier audit commits.
   - Trim `CODING_STANDARDS.md` to severe failure criteria (Hard Violations), `file:line` evidence expectations, skipping CI-covered checks, and a nit/Judgement-Call cap (e.g., `<= 5`) to prevent endless review-fix loops.
   - Leave pushing, GitHub branch settings, and personal global settings (`~/.t3/userdata/settings.json`, OS/container sandbox config) to the user as ready-to-apply snippets and commands.
3. **Verify enforcement negatively**:
   - Verify every new or strengthened lint rule against **negative fixtures** (proving failure on synthetic violations).
   - Verify any `Stop` / check hook in a clean fresh clone (temp folder without ignored secret files): once green (`decision: "stop"`) and once with an intentionally broken test (`decision: "continue"` with failure reason), cleaning up temp retry state afterward.
   - Run the repo's full check suite until green and commit this enforced base.

**Completion criterion**: Enforced base green on full checks, negative fixtures and hook failure paths observed failing and recovering, edit guards applied last, and user-owned settings documented.

## Phase 3: Pre-Registered Blinded Ablation Eval (Full Mode Only)

Skip this phase in **Setup & Prose Audit** mode. In **Full Blinded Ablation** mode, read [`ABLATION-PROTOCOL.md`](ABLATION-PROTOCOL.md) and execute all four stages in order:

1. Construct three sibling commits (`eval/cond-A`, `eval/cond-B`, `eval/cond-C`) directly off the enforced base commit (never stacked), all passing the mechanical lint suite.
2. Pre-register tasks, the 100-point rubric (`60` automated/hidden probes + `40` blinded judge), and the binding `+2.0` median prune rule in a scratch protocol file.
3. Run `3 × 3 × N_tasks` fresh isolated worktree replicates in bounded parallel waves and audit every transcript for actual file opens and zero leaks.
4. Score automated gates + hidden probes in a detached eval worktree, build stripped opaque diff packets (`S01..SN`), and grade with a separate higher-tier judge model.

**Completion criterion**: All replicates executed, transcripts audited with zero leaks, hidden probes scored, and blinded judge JSON collected.

## Phase 4: Prune, Convert Failure Modes & Report

1. **Apply pruning**:
   - **Full Ablation mode**: Unblind scores, apply the pre-registered `+2.0` prune rule to select the winning doc set on the working branch, delete every failed file/section, and remove temporary `eval/cond-*` branches/worktrees.
   - **Setup & Prose Audit mode**: Delete every classified restatement, no-op, stale workaround, and newly enforced rule; rewrite surviving judgment rules as concise plain sentences with *why*.
2. **Convert recurring failure modes into checks instead of prose**:
   - For every failure mode recurring in `>= 2` ablation replicates, or in `>= 2` recent merged PR review comments/reverts (mine the last ~50 merged PRs via `gh` when repo history exists), convert it into an executable lint rule, type constraint, production fix, or regression test.
   - Add at most one concise line to `CODING_STANDARDS.md` only when no mechanical check can catch the pattern.
3. **Final verification & report**:
   - Run the repo's full verification suite on final `HEAD`.
   - Deliver a concise report (placing full inventories and raw score tables in an artifact when large) covering:
     1. Prose inventory (before/after byte counts) and stale rules/workarounds pruned.
     2. Enforcement added (lints, tests, Antigravity/git hooks, CI/`CODEOWNERS`/`CODING_STANDARDS.md`) and real bugs caught.
     3. Ablation scorecard & transcript audit (Full mode: per-task/overall medians, binding prune decision, docs opened 0 times, leak verification).
     4. Recurring failure modes converted into checks (from eval replicates and/or PR history).
     5. Next steps left for the user: global hook/settings snippets, GitHub branch protection / container isolation settings, and anything that could not be verified locally.
