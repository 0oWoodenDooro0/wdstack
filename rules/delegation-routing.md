---
trigger: always_on
---
# Delegation & Model Routing

Follow the **escalate-only-when-needed ladder**: keep trivial edits and coordination/planning in the main session; delegate clear ticket implementation/tests to **Coding** (`swift-qwen4`), and escalate to cloud subagents or worktrees for bugfixes, architecture changes, fresh-context review, heavy-context offload, or true parallelism.

- **Lightweight read-only lookups** (no worktree): prefer Antigravity's native `research` / `invoke_subagent` to avoid full T3 thread cold-start overhead.
- **T3 `delegate_task`**: use for **Coding** delegation, `isolation: "worktree"`, async implementation/review, or explicit tier overrides. Pass `target` and `target.options` as JSON objects from `orchestrator_capabilities` (e.g. `{"thought_level": "medium"}`, or `{"thinking": "medium"}` for `pi`).
- **Tiers** (pick the lowest tier that fits):
  - **Fast** (`gemini-4-hydrogen`, `thought_level: "low"`): broad read-only surveys (`context-map.md`), trivial summaries/scans.
  - **Coding** (`pi` / `strata/swift-qwen4-35b-a3b-iq4_xs`, `thinking: "xhigh"`): implementing well-specified tickets, mechanical edits/refactors, and writing/updating tests (escalate to `Standard` on retry or if `pi` is unavailable).
  - **Standard** (`gemini-4-hydrogen`, `thought_level: "medium"`): architecture/structural changes, bugfixes, `Standards Review`, primary-source research, or cloud retry/fallback from `Coding`.
  - **High-reasoning** (`gemini-4-neon`, `thought_level: "medium"` or `"high"`): `Spec Review`, complex cross-module/concurrency bugs, major architecture trade-offs, or retries after `Standard` fails.
