# Coding Standards

Review standards for this repository. Read during `$code-review` (base-locked against the target branch) and localized self-checks in `default-coding-loop.md`—not loaded during normal implementation.

Keep this file concise and judgement-focused. If a rule can be enforced mechanically by a linter, typechecker, pre-commit hook, or CI check, put it there instead of here.

## Hard Violations (Blocking)

- **Security & access boundaries**: leaked secrets/credentials, bypassed auth/permission checks, unvalidated trust-boundary input, or injection vectors.
- **Silent data loss or corruption**: swallowed errors on critical paths, unguarded destructive mutations, or broken persistence/transaction invariants.
- **Gate & test integrity**: unauthorized test skips (`.skip`, `@Disabled`, `@Ignore`), weakened assertions on existing tests, newly added linter suppressions without justification, or unrequested weakening of CI/hook/linter configs.
- _(Add repo-specific non-mechanical invariants here only as real bugs or `$retro` findings warrant them.)_

## Judgement Calls (Non-Blocking)

- Cap low-severity Judgement Calls / nits at **5 per review**; bound remediation rounds at **2**.
- Back every behavioral claim with `file:line` evidence and flag systemic patterns once rather than repeating per line.
- Skip lockfiles, generated code, formatting, and anything automated linters, typecheckers, or CI already enforce.

## Regression Hotspots

_(Add coupling notes uncovered by bugs or `$retro`, e.g. "When X changes, verify Y".)_
