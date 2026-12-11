---
trigger: always_on
---
# Delegation & Model Routing

Follow the **escalate-only-when-needed ladder**: keep localized work (`<= 5` files) and single sequential tickets (when main context is clean) in the main session; escalate to subagents or worktrees only when fresh-context review, heavy-context offload, explicit tier overrides, or true parallelism pays off.

- **Lightweight read-only lookups** (no worktree): prefer Antigravity's native `research` / `invoke_subagent` to avoid full T3 thread cold-start overhead.
- **T3 `delegate_task`**: use for `isolation: "worktree"`, async implementation/review, or explicit tier overrides. Pass `target` and `target.options` as JSON objects from `orchestrator_capabilities` (e.g. `{"thought_level": "medium"}`).
- **Tiers** (pick the lowest tier that fits):
  - **Fast** (`gemini-4-hydrogen`, `thought_level: "low"`): broad read-only surveys (`context-map.md`), trivial summaries/scans.
  - **Standard** (`gemini-4-hydrogen`, `thought_level: "medium"`): scoped implementation tickets, mechanical refactors, `Standards Review`, primary-source research.
  - **High-reasoning** (`gemini-4-neon`, `thought_level: "medium"` or `"high"`): `Spec Review`, complex cross-module/concurrency bugs, architecture trade-offs, or retries after Standard fails.
