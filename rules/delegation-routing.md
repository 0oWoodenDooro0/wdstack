---
trigger: always_on
---
# Delegation & Model Routing

Follow the **escalate-only-when-needed ladder**: keep coordination/planning, trivial 1–2 spot edits, localized post-diagnosis bugfixes, and High-Risk/complex concurrency logic in the main session; default well-specified single-slice/ticket implementation, checklist fixes, and tests to **Coding** (`leanqwen-35b-a3b-iq4_nl`, **1 active local `pi` task at a time — run sequentially one-by-one rather than overflowing to cloud just for parallelism**), and use cloud `Standard`/`High-reasoning` for bugfixes, architecture/structural changes, fresh-context review, retries, or when the user asks for parallel speed.

- **Lightweight read-only lookups** (no worktree): prefer Antigravity's native `research` / `invoke_subagent` to avoid full T3 thread cold-start overhead.
- **T3 `delegate_task`**: use for **Coding** delegation, `isolation: "worktree"`, async implementation/review, or explicit tier overrides. Pass `target` and `target.options` as JSON objects from `orchestrator_capabilities` (e.g. `{"thought_level": "medium"}`, or `{"thinking": "low"}` / `{"thinking": "high"}` for `pi`; never `"xhigh"`).
- **Tiers** (pick the lowest tier that fits):
  - **Fast** (`gemini-helium`, `thought_level: "low"`): broad read-only surveys (`context-map.md`), trivial summaries/scans.
  - **Coding** (`pi` / `strata/leanqwen-35b-a3b-iq4_nl`, 256K ctx, default `thinking: "low"`, bump to `"high"` for heavier multi-file slices; never `"xhigh"`): default for well-specified single-slice features/tickets (use `isolation: "shared"` on single-branch Direct work), mechanical edits/refactors, review-checklist remediations, and writing/updating tests — **run 1 `pi` task at a time sequentially**, size each dispatch to `<= 3–4` prod files / `<= ~500` LOC, include the absolute working directory (`cwd`) and immutable API/storage contracts in the brief, and keep pointers focused on exact target files rather than large whole-repo docs (split larger features into sequential `pi` slices so each finishes compact-free; escalate to `Standard` only on retry, unavailable `pi`, or user-requested parallel speed).
  - **Standard** (`gemini-helium`, `thought_level: "high"`): architecture/structural changes, cross-world/security-boundary protocols, bugfixes, `Standards Review`, primary-source research, cloud retry/fallback from `Coding`, or user-requested parallel speed.
  - **High-reasoning** (`gemini-4-neon`, `thought_level: "medium"` or `"high"`): `Spec Review`, complex cross-module/concurrency bugs, major architecture trade-offs, or retries after `Standard` fails.
