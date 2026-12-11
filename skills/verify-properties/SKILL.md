---
name: verify-properties
description: Formally check pure domain logic (state machines, money, permissions, parsers) via explicit-state model checking, six-property specs, and mutation red-proof.
disable-model-invocation: true
---

# Verify Properties

Extract checkable properties from pure domain logic, verify them against real functions with the cheapest tool that can fail, prove each check catches planted defects, and report certainty honestly.

## 1. Isolate Pure Logic

Identify the well-defined core: state transitions, money/ledger math, pricing, quotas, permissions, parsers, or protocols. If rules live inside UI or I/O handlers, extract them into pure functions first so the model calls real production code directly.

## 2. State the Six Properties

Write each property as a falsifiable sentence using the repo's `GLOSSARY.md` vocabulary:

| Property | Question | Model Hook |
|---|---|---|
| **State** | What shape and value domain can exist? | `init()` + plain JSON state |
| **Transitions** | How can state change, and which boundary values must be tried? | `actions[]` (`params`, real `apply`) |
| **Preconditions** | When is each step allowed, and how must refusal behave? | `action.pre` + `refuses: 'throw' \| 'unchanged'` |
| **Postconditions** | What holds for every changed field (and unchanged fields) after a step? | `action.post` (one clause per changed field) |
| **Invariants** | What holds in every reachable state? | `invariants[]` |
| **Liveness** | From state A, what state B must eventually be reached, under what fairness? | `liveness[]`, `terminal`, `assumptions` |

## 3. Pick the Cheapest Tool That Can Fail

Stop at the first tier that fits:

1. **Explicit-state checker** (finite models up to ~200k states): copy `/home/user/.gemini/config/skills/verify-properties/assets/property-checker.mjs` (zero-dependency Node script) into the project's test/verify directory, wire `apply` to real exported functions, and run `node <checker>.mjs`.
2. **Property-based testing** (large input domains): use the repo's PBT library (`fast-check`, `jqwik`, `Hypothesis`, `proptest`) for invariant and round-trip checks. Label level `sampled`.
3. **Model checker / prover** (multi-actor concurrency or unbounded proofs): use TLA+/TLC, Alloy, Kani, or Lean only when the repo already supports or can cheaply run it.

For multi-module workflows, verify each block first, then add one **system model** whose transitions call real functions across seams so Block A's postconditions are tested against Block B's preconditions.

## 4. Close Hidden Model Holes

Before trusting a green run, enforce four checks:

1. **Boundary inputs (`values`)**: Include `0`, negative numbers, fractions, and out-of-range limits in `params` where numeric steps can run; document intentional exclusions explicitly (`leavesOut`).
2. **Per-field postconditions (`pinned`)**: Pin every field a transition mutates so changing a field to a wrong value fails a postcondition or invariant.
3. **Explicit refusal semantics (`refuses`)**: Declare `'throw'` or `'unchanged'` so silent no-ops cannot pass as valid refusals.
4. **Whole-result sanity tests**: Keep a few ordinary literal-comparison unit tests to catch fields the model did not include.

## 5. Prove Red (Mutation Check)

A check that has never failed proves nothing:

1. Introduce at least one real single-edit defect in a throwaway copy (or temporary local edit reverted immediately afterward)—such as flipping a comparison, dropping a guard, changing rounding, or turning `throw` into a quiet `return`.
2. Confirm the check fails with a message pointing at the defect and shortest counterexample trace.
3. For critical code, test multiple single-edit mutations (or run the repo's mutation tool) and inspect every surviving mutant to separate equivalent edits from real model gaps.
4. Revert all planted defects and re-run the check on clean `HEAD` to observe green output.

## 6. Report Certainty Honestly

State all five items in your summary (and in PR / Executive Review notes):

- **Level**: strictly `exhaustive` (all reachable model states visited), `bounded` (hit state/depth limit; liveness undecided), or `sampled` (chosen/random inputs). Reserve the word "verified" for `exhaustive` passes within stated bounds.
- **Counts & command**: exact check counts, states explored, and rerun command.
- **Red-proof**: which planted defect(s) failed and how many survived (if mutated).
- **Assumptions & exclusions**: bounds, unmodeled concurrency, clock/network, and any waived files.
- **Findings**: if real code violates a property, report the shortest counterexample steps and impact before fixing.

**Completion criterion**: Properties run against real production code, every check was observed red on a planted defect and green on clean `HEAD`, and the final report records the exact certainty level, counts, and assumptions.
