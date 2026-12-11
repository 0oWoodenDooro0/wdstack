---
name: test-audit
description: "Audit and prune low-signal tests while preserving behavioral seam coverage."
disable-model-invocation: true
---

# Test Audit

Prune low-signal tests that break on refactors, fail non-deterministically, or pad coverage, while keeping every real invariant guarded at a public seam. Consult the `tdd` skill for seam and system-boundary mocking rules.

## 1. Scope & Baseline

- Identify target test files and their production seams.
- Check `AGENTS.md` and CI config for the test command, repeat/shuffle flags, and enforced coverage thresholds.
- Scan git churn (tests constantly edited during refactors) and flake smells (sleeps, retries, `skip`, live network).
- For large suites (>30 test files), narrow scope by package/module or partition read-only classification across parallel Fast-tier `delegate_task` children (keeping each edit batch small, <= ~10 files).

## 2. Classify Every Test

Check each test against the low-signal taxonomy:

- **Implementation-coupled**: mocks owned internals, tests private helpers, asserts internal call counts/order, or inspects internals via side channels.
- **Flaky**: depends on wall-clock sleeps, races, shared mutable state, execution order, live external services, or uncontrolled time/RNG/locale.
- **Coverage-padding**: tests trivial getters/setters/DTOs, type/compiler guarantees, framework behavior, or unreachable branches.
- **Tautological / assertion-free**: recomputes expected values with production logic, mocks the subject under test, or checks only vacuous outcomes (`toBeDefined`, "does not throw").
- **Redundant**: duplicates behavior already covered by a stronger seam/integration test, or repeats the same equivalence class.
- **Brittle snapshot**: oversized serialized/DOM/log blobs routinely rubber-stamped on diff.

Assign one verdict per test/block:

- **Delete**: zero unique behavioral signal. **Coverage-gap check**: cite the covering seam test or explain why the assertion is vacuous. If it is the *sole* guard for a real invariant, use `Rewrite at Seam` or `Stabilize`.
- **Consolidate**: merge overlapping cases into one seam or parameterized test.
- **Rewrite at Seam**: real uncovered behavior coupled to internals or snapshots—specify target public seam.
- **Stabilize**: real behavior with non-determinism—fix at the determinism seam (fake clock/RNG, isolated state, condition wait); treat retries and longer sleeps as non-fixes.
- **Keep**: high-signal seam test or regression guard for a real bug/invariant.

## 3. Report & Approval Gate (Read-Only)

Present the report **before modifying any file**: verdict counts, CI coverage-gate impact, candidates (`file:line`, tag, evidence/coverage-gap proof, target seam), and a brief summary of retained guards. Ask the user to approve scope before editing.

## 4. Apply & Verify

- For `Rewrite at Seam` and `Stabilize`, write and pass the replacement test before removing the old one.
- Delete approved tests and clean up orphaned helpers, mocks, fixtures, and imports.
- Run the repo's lint/baseline-tighten and test command from `AGENTS.md`; re-run stabilized tests multiple times (or shuffled) to confirm determinism. When edits touch production code or exceed localized review thresholds, run `code-review` before committing.
