---
trigger: always_on
---
# Default Coding Loop

For production code, test, refactor, or guardrail edits (exempt pure docs, trivial config/typo tweaks, user opt-out, or delegated children whose coordinator owns review). If the user sets a hard deadline to freeze features and ship one working path (**Deadline/Wrap-up**), follow `$HOME/.gemini/config/skills/wrapup/SKILL.md` instead of this loop.

- **High-Risk / Irreversible** (default here when uncertain): financial/money behavior (payments, billing, pricing, refunds, ledger, trading), irreversible data/state mutations (destructive DB migrations, backfills, mass external writes/notifications, infra teardown), or security/access boundaries (auth, permissions, secrets, keys).

1. **Domain check**: Check `GLOSSARY.md` and relevant `docs/adr/` if present. If a change contradicts an accepted ADR or adds a domain term, read `$HOME/.gemini/config/skills/domain-modeling/SKILL.md`, flag `Contradicts ADR-XXXX`, and ask before altering the ADR.
2. **TDD + Proof**: For behavior changes and bug fixes, follow `$HOME/.gemini/config/skills/tdd/SKILL.md` (`red → green` vertical slices, targeted tests per slice). For high-risk pure domain logic (state machines, billing/money, permissions, parsers), also run `$HOME/.gemini/config/skills/verify-properties/SKILL.md`. For web UI changes when visual/browser verification is requested or a repo Playwright UI suite exists, run `$HOME/.gemini/config/skills/ui-qa/SKILL.md`; for Android/iOS UI changes when an emulator/simulator is available or requested, verify via `device_open` + `agent-device` and attach screenshots. Never declare done without observing fresh verification pass output on current `HEAD`. Offload multi-file refactors to a Standard-tier child only when parent context is heavy.
3. **Tiered review**:
   - **Localized (`<= 3` prod files, `<= ~100` changed lines, non-high-risk)**: Concise inline self-check against `CODING_STANDARDS.md` and `git diff` (no review delegate).
   - **Substantive (`> 3` prod files, `> ~100` changed lines, High-Risk, or `$code-review`)**: Run `$HOME/.gemini/config/skills/code-review/SKILL.md` before handing back. If remediation changes a shared signature across multiple files, delegate edit + verification + commit to one Standard-tier child.
