---
name: implement-spec
description: "Implement the result of $to-spec and $to-tickets in code using T3 Code delegated tasks and isolated worktrees."
disable-model-invocation: true
---

You have been provided a spec and associated tickets describing how to implement it. If the repository has no documented issue-tracker or PR workflow, ask the user how tickets are tracked before starting.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets form a **task graph** with blocking relationships between them. There is always a **frontier** of tickets ready to be worked on.

### Ticket States
- **Blocked**: Has unresolved dependencies in the task graph.
- **Unoccupied (Ready)**: All dependencies merged into the integration branch, and no delegated task is currently working on it.
- **In-Flight (Occupied)**: A delegated task is actively working on the ticket.
- **Merged (Done)**: Successfully implemented and merged into the integration branch.

## Delegation & Isolation Rules

Route every `delegate_task` (`mode: "async"`, omitting `runtimeMode`) per `/home/user/.gemini/config/rules/delegation-routing.md`:
- **Isolation & Main-Session Fast Path**:
  - **Single ready ticket (`Frontier == 1`, `In-Flight == 0`)**: implement directly in the main session (per `delegation-routing.md` and `/home/user/.gemini/config/skills/tdd/SKILL.md`) when coordinator context is clean; use `delegate_task(isolation: "shared")` only when context is heavy or an explicit tier override is needed.
  - **Sequential Coding-tier queue (`pi` / `leanqwen-35b-a3b-iq4_nl`)**: when ready tickets fit **Coding** tier per `delegation-routing.md`, run them **one at a time sequentially** (`isolation: "shared"`, or `"worktree"` if running alongside a cloud ticket) instead of spilling routine tickets to cloud `Standard` solely for parallelism.
  - **Concurrent cloud frontier (`Frontier > 1` or `In-Flight > 0`)**: when multiple tickets genuinely require cloud tiers (`Standard`/`High-reasoning`) or the user asks for parallel speed, dispatch each concurrent ticket in the same turn with `isolation: "worktree"` so parallel edits and tests stay conflict-free.
  - Use `isolation: "shared"` for single active delegates, research, review, and heavy-context offload.
- **Sparse Communication & Coordinator Isolation**: Brief delegates with **context pointers** (`/home/user/.gemini/config/skills/implement/references/implementer.md`, `/home/user/.gemini/config/skills/tdd/SKILL.md`, `AGENTS.md`, staged `<coordinator-scratch>/spec.md`, ticket issue number, verified `context-map.md` path, integration branch/commit) rather than pasting file contents. For delegated tickets, keep the coordinator out of reading full implementation/test files—only inspect exact conflict lines during a merge conflict or `<= 3`-file remediations.

## Steps

Track ticket graph state directly in `<coordinator-scratch>/spec.md` (skip `update_steps`).

### 1. Read Task Graph
Read `docs/agents/issue-tracker.md` (if present) before any issue or PR tool call so tracker key format and default PR base branch conventions are in context even after compaction.

Check `test -s <coordinator-scratch>/spec.md` first: if already populated by `$to-spec` / `$to-tickets` in this thread (with the spec and every ticket's ID, acceptance criteria, and blocking edges), reuse it directly and skip re-fetching issues. Otherwise, read the spec and all tickets from the issue tracker and write them into `<coordinator-scratch>/spec.md` once so Research, Implementers, and Spec Review read a single local file.

Map dependency edges and determine the initial **frontier** of unoccupied tickets. For phased migrations, verify which downstream ticket owns retiring legacy seams and assign cleanup ownership explicitly before Step 6.

**Completion criterion**: `<coordinator-scratch>/spec.md` is staged, and every ticket in the spec is accounted for with its dependencies, cleanup ownership, and initial state (`Unoccupied` or `Blocked`).

### 2. Exploration & Shared Context Map
Check `test -s <coordinator-scratch>/context-map.md && wc -l <coordinator-scratch>/context-map.md` first: if already populated from `$grill-with-docs` in this thread, reuse it directly and skip dispatching a second research task.

Otherwise, when `>= 2` tickets touch shared modules, conventions, or unfamiliar APIs, dispatch a **Fast-tier** `research` child following **Codebase Context-Map Mode** in `/home/user/.gemini/config/skills/research/SKILL.md`, passing `<coordinator-scratch>/spec.md` and issue numbers. Verify `test -s <coordinator-scratch>/context-map.md && wc -l <coordinator-scratch>/context-map.md` before dispatching implementers (avoid loading the full map into coordinator context).

**Completion criterion**: `<coordinator-scratch>/context-map.md` exists and is non-empty (when generated).

### 3. Create Integration Branch
- Create and check out the integration branch from the target base branch (e.g. `master`/`main` or current thread branch). Ensure any base changes are committed and the working tree is clean (`isolation: "worktree"` checks out from the parent commit `HEAD`; uncommitted edits stay out).

### 4. Execute or Dispatch Unoccupied Frontier Tickets
- **If only 1 ticket is ready and 0 tickets are in-flight**:
  - If the ticket is scoped (`<= 5` files) and coordinator context is clean, implement and commit directly on the integration branch per `/home/user/.gemini/config/skills/tdd/SKILL.md` (zero cold-start overhead).
  - Otherwise dispatch one `delegate_task` (`role: "implementation"`, `mode: "async"`, `isolation: "shared"`, tier per `delegation-routing.md`: **Coding** for well-specified tickets, **Standard**/**High-reasoning** for structural/complex work).
- **If 2+ tickets are ready (or any ticket is already in-flight)**:
  - Route well-specified tickets to **Coding** (`pi` / `leanqwen-35b-a3b-iq4_nl`) **one at a time sequentially** (`isolation: "shared"` when alone, `"worktree"` when running alongside a cloud ticket) rather than overflowing to cloud `Standard` just for parallelism.
  - Dispatch any ready tickets that genuinely require cloud tiers (`Standard` / `High-reasoning`, or user-requested parallel speed) concurrently in the same turn via `delegate_task(role: "implementation", mode: "async", isolation: "worktree")`.

**Task Brief** (for every ticket):
- Context pointers to `/home/user/.gemini/config/skills/implement/references/implementer.md`, `/home/user/.gemini/config/skills/tdd/SKILL.md`, `AGENTS.md`, ticket issue number/title, staged `<coordinator-scratch>/spec.md`, verified `<coordinator-scratch>/context-map.md` path (when generated), seam interface file, and the integration branch name + `HEAD` commit SHA. Keep the brief sparse when the pointed spec/ticket already carries the prose.
- In parallel worktrees (`isolation: "worktree"`), state ticket-specific file/registry boundaries and any legacy-seam retirement ownership.
- Include `Resource posture` (`fast / narrow` for small well-scoped tickets; `thorough / high-risk` for concurrency/security/financial seams) when pacing matters, plus ticket-specific guardrails or escalation triggers only when a ticket carries non-obvious seam or compatibility risks (standing boundaries live in `implementer.md`).

### 5. Integrate Completed Work and Re-saturate Frontier
When a delegated implementer completes and wakes this thread (read `summary` via `task_status`):
1. Merge immediately without pre-reading the child's implementation files: if it ran in an isolated worktree (`isolation: "worktree"`), the **coordinator** merges its branch or commit SHA directly into the integration branch (`git merge <branch-or-sha>` — never spawn a `merger` child). If the child reported `Harness / Env Friction`, append a 1-line entry (`- YYYY-MM-DD | <project|global> | <category> | <friction & file/command>`) to `/home/user/.gemini/config/friction-log.md`.
   - **Conflict Localization**: If a merge conflict occurs, never guess line numbers or page through files with `read_file`. Immediately run:
     ```bash
     git diff --name-only --diff-filter=U
     grep -n -E "^(<<<<<<<|=======|>>>>>>>)" <conflictedFile>
     ```
     to locate exact conflict markers and resolve them directly.
   - Leave worktree cleanup to T3 Code (never run `git worktree remove` on a T3-managed worktree). Tasks run with `isolation: "shared"` already committed on the integration branch.
2. If an implementer stops mid-task (e.g. quota limit or interruption), finish inline if `<= 3` files remain and coordinator context is clean; otherwise resume via `t3_thread_send` (`threadId`) or dispatch a fresh `delegate_task` on the integration branch. Cap retries at **2 attempts per ticket** (escalating tier once on retry); if still blocked, pause and escalate to the user. Keep any resume/handoff brief to narrow targeted tests during inner-loop iteration and one bundled pre-commit formatting, static/standards check, and package-level test run per `AGENTS.md` before `git commit`.
3. Update the ticket status in the issue tracker (or verify it closes upon PR merge).
4. Recalculate the ticket frontier. When `>= 3` tickets exist in an interactive run and ~70% of tickets (or all trunk/core seams before final wiring) are now `Merged (Done)` for the first time, render the **70% Milestone** HTML checkpoint (`/home/user/.gemini/config/skills/ship/references/executive-review.md`) only if a spec divergence, unplanned scope expansion, or high-risk trade-off surfaced (or the user requested a visual milestone). If newly unblocked tickets appear and no pause was triggered, **immediately dispatch them** per Step 4.

**Completion criterion**: Every ticket in the task graph is in the `Merged (Done)` state on the integration branch and the coordinator working tree is clean.

### 6. Mandatory Code Review Gate (Blocking)
Once all tickets are merged into the integration branch, read `/home/user/.gemini/config/skills/code-review/SKILL.md` and run it end-to-end (using Mode B parallel two-axis review for multi-ticket integration branches, and following Step 5 **Remediation & Re-check Protocol**).

**Completion criterion**: Zero unaddressed Hard Violations or Spec Missing/Divergences remain on `HEAD` (and any Judgement Call polish has completed its single scoped re-check).

### 7. Finalize and Report
1. After Step 6 exits on the final commit, run the repo's full pre-PR verification and CI-parity checks defined in `AGENTS.md` **once** directly in this thread (following `t3-background-commands.md` with `schedule` if `>10s`; never concurrently with Step 6 tasks). Only report a full-suite pass after the full suite executes on `HEAD`. (Leave `git push`, PR creation, CI watch, and final issue closing to `ship` or the caller.)
2. Output the completion report summarizing:
   - Integration branch, implemented tickets, and commit SHAs
   - Two-axis Code Review results, remediations, and a concise bulleted list (with file/line) of any remaining non-blocking Judgement Calls or Spec Divergences so the user can review them without a follow-up turn
   - Full local verification status

**Completion criterion**: Full local verification and CI-parity checks pass cleanly on the final commit of the integration branch.
