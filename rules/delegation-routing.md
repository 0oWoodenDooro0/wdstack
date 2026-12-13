---
trigger: always_on
---
# Delegation & Model Routing

Follow the **escalate-only-when-needed ladder**: keep trivial edits and coordination/planning in the main session; delegate clear ticket implementation, checklist fixes, and tests to **Coding** (`swift-qwen4`, **max 1 active local `pi` delegate at a time**), and use cloud `Standard` for concurrent wave overflow, bugfixes, architecture changes, fresh-context review, or heavy-context offload.

- **Lightweight read-only lookups** (no worktree): prefer Antigravity's native `research` / `invoke_subagent` to avoid full T3 thread cold-start overhead.
- **T3 `delegate_task`**: use for **Coding** delegation, `isolation: "worktree"`, async implementation/review, or explicit tier overrides. Pass `target` and `target.options` as JSON objects from `orchestrator_capabilities` (e.g. `{"thought_level": "medium"}`, or `{"thinking": "xhigh"}` for `pi`).
- **Tiers** (pick the lowest tier that fits):
  - **Fast** (`gemini-4-hydrogen`, `thought_level: "low"`): broad read-only surveys (`context-map.md`), trivial summaries/scans.
  - **Coding** (`pi` / `strata/swift-qwen4-35b-a3b-iq4_xs`, `thinking: "xhigh"`): implementing well-specified tickets, mechanical edits/refactors, review-checklist remediations, and writing/updating tests — **run 1 `pi` task at a time** (route additional parallel worktrees in the same wave, retries, or unavailable `pi` to `Standard`).
  - **Standard** (`gemini-4-hydrogen`, `thought_level: "medium"`): concurrent parallel worktrees beyond the 1 local `pi` slot, architecture/structural changes, bugfixes, `Standards Review`, primary-source research, or cloud retry/fallback from `Coding`.
  - **High-reasoning** (`gemini-4-neon`, `thought_level: "medium"` or `"high"`): `Spec Review`, complex cross-module/concurrency bugs, major architecture trade-offs, or retries after `Standard` fails.
