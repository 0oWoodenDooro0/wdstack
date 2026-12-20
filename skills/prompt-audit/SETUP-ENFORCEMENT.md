# Setup & Harness Enforcement Reference (Antigravity + T3 Code)

Disclosed reference for [`prompt-audit`](SKILL.md) Phases 1, 2, and 4.

## 1. Transcript-Safe Inspection

Inspect local configuration without leaking secrets into the conversation transcript:

- Discover ignored files that may hold secrets without reading them:
  ```bash
  git ls-files --others --ignored --exclude-standard --directory
  ```
- Leave credential stores closed: `.env*`, `~/.t3/userdata/secrets/`, `~/.gemini/.env`, `~/.gemini/oauth_creds.json`, `~/.gemini/antigravity/mcp_oauth_tokens.json`, `~/.gemini/config/mcp_config.json`, `~/.aws/credentials`, `~/.ssh/id_*`, `~/.netrc`.
- Inspect local settings (`~/.t3/userdata/settings.json`, etc.) keys and counts via `jq` rather than printing raw values.
- Read default-branch protection and CI workflows read-only (e.g., `gh api`, `gh pr list`). Never mutate personal settings, GitHub branch rules, or push branches directly; provide snippets and commands for the user to apply.

## 2. Prose Anti-Patterns & Hard-Rule Triage

### What to Remove or Rewrite

| Prose pattern | Problem on modern models | Action |
| --- | --- | --- |
| Codebase / folder / stack descriptions | Agent reads the code; prose drifts | Delete |
| "Think hard", "be thorough" | Controlled by `thought_level` / model tier (`delegation-routing.md`) | Delete |
| All-caps `IMPORTANT`, `MUST`, `NEVER DO THIS` | Models over-apply rules off-target | Keep only if needed as plain sentence with **why** |
| Step-by-step instructions in root docs | Models choose steps from the goal; bloats every turn | Delete, or move genuine procedures (release, app verify) to an on-demand skill |
| Workarounds for old-model mistakes | Sediment from weaker models | Delete or verify via ablation; re-audit after model upgrades |
| Tool-checkable rules (formatting, imports, lints) | Probabilistic in prose; lost on compaction | Enforce via linter, hook, or CI first, then delete |

Root instructions (`AGENTS.md` / `GEMINI.md`) should keep only what cannot be discovered from code: undocumented external/legacy dependencies, exact test/check commands, and irreducible judgment calls written plainly with their **why** (explaining *why* tells the model where the rule does *not* apply).

### Routing Hard Rules (`never`, `always`, `must`, `don't`)

Apply the **reversibility test** first: *"If the agent gets this wrong once, can you take it back?"*

- **Reversible code mistakes** → Leave to the model + tests + fresh-context `code-review`.
- **Irreversible actions or secret exposure** (reading secrets into transcripts, discarding uncommitted changes, force-push, merge, publish, deploy, deleting data, bypassing git hooks) → **`PreToolUse` safety hook** (`hooks/pre-tool-safety.py`) + **`.githooks/pre-commit`** + **isolated environment** + **branch protection**.
- **Deterministic quality / check execution** (formatting, linting, type boundaries, running checks before stop) → **Linter / type / test + `PostToolUse` or `Stop` hook + CI**.
- **Skill-local or delegate-local rule** → Keep scoped to that skill or delegate brief; never promote it into a global `PreToolUse` block that interferes with unrelated work.
- **Plain-sentence residue** → Keeping at most one plain sentence in `AGENTS.md` alongside an Antigravity hook is justified only when delegated workers or non-Antigravity providers (e.g., `pi` or remote linked environments) that do not run `~/.gemini/config/hooks.json` need visibility into the boundary.

## 3. Antigravity Hook Guards & Runtime Isolation

- **`PreToolUse` hooks (`~/.gemini/config/hooks.json`, e.g., `hooks/pre-tool-safety.py`)**:
  - Return JSON on stdout: `{"decision": "allow"}`, `{"decision": "deny", "reason": "..."}`, or `{"decision": "force_ask", "reason": "..."}`.
  - Match `read_file` against credential paths and repo `.env*` files, and match `run_command` against irreversible commands (`git commit --no-verify`, `git push --force`, `git reset --hard`, `git checkout --`, `git clean -fd`, `git stash drop`, `gh pr merge`, publish/deploy/delete scripts, credential exfiltration pipes).
  - Match `edit_file|write_file` when enforcing session-level edit guards on protected test/check/hook paths. **Apply edit guards last** in a single final edit so they do not block earlier audit commits.
- **Know command-text bypasses**: Regex command guards miss alternate forms (`git checkout .`, `sh -c '...'`) and runtime file reads (`grep -r`, `source .env`, or a dependency/test script opening `.env`).
- **Environment isolation (user-applied)**:
  - Keep tests runnable against dedicated fake test env files rather than real local `.env` secrets.
  - For untrusted dependencies or long autonomous runs, isolate execution in a container/VM/sandbox with minimal network egress, minimal token scopes, and no host credential mounts.

## 4. Hard-to-Fool Checks, Verification & Stop Hooks

- **Hard-to-fool acceptance tests**: Prefer tests that cannot pass while the feature is broken:
  - **End-to-end**: exercises a real user flow from the outside.
  - **Property**: generates many inputs to break invariants that must always hold (see `verify-properties`).
  - **Differential**: runs generated inputs through old and new code and compares outputs (ideal for migrations/refactors).
- **Runnable verification flow**: Provide a project verification script or skill (e.g., `ui-qa` or repo verify script) with exact commands to install, start, and seed test data from a fresh headless clone, exercise the changed path plus a failure path, and capture observed output or screenshots.
- **Canonical fast check script (`scripts/check.sh` or repo check command)**: runs from a fresh clone, installs/starts dependencies only when needed, stays fast (`<= ~2 min`), prints a short failure summary, and exits non-zero if anything fails. Move slow suites to CI.
- **Antigravity `PostToolUse` & `Stop` hooks (`~/.gemini/config/hooks.json`)**:
  - `PostToolUse` (`edit_file|write_file`): fast syntax/lint checks on every edit (e.g., `hooks/post-edit-lint.py`).
  - `Stop` hook: reads JSON payload on stdin and prints `{"decision": "stop"}` on pass or `{"decision": "continue", "reason": "<tail of failures>"}` on failure so the agent fixes broken checks even after compaction.
  - Cap retries (e.g., max 3 attempts via a temp counter) so unfixable failures do not loop indefinitely, and avoid long-running suites inside synchronous hooks (respect hook `timeout`).
  - **Negative verification**: Test the check/Stop hook in a fresh temp clone (no ignored secret files): once green (`decision: "stop"`), once with an intentionally broken test (`decision: "continue"` with actionable failure output), then clean up the temp clone and retry counter.

## 5. CI, Anti-Tampering (`CODEOWNERS`) & Branch Protection

- **CI workflow**: Run `scripts/check.sh` (or repo check command) plus slow checks on every PR. Never place required jobs behind skippable `if:` conditions, and isolate deploy secrets in a GitHub environment restricted to the default branch.
- **Anti-tampering**: Protect every file that decides what passes using **both** session edit guards (`PreToolUse` on `edit_file|write_file`) and `.github/CODEOWNERS`:
  - `.github/`, `.githooks/`, `scripts/check.sh`, acceptance test folders, `CODING_STANDARDS.md`, build/type/lint configs (`package.json`, `tsconfig.json`, `pyproject.toml`, etc.), and repo-specific high-risk paths.
- **Branch protection (user checklist)**: Require a PR, required CI job pinned by name to the CI provider, code-owner review (if team), resolved conversations, up-to-date branch, dismiss stale approvals on new pushes, and enforce for admins.

## 6. Fresh-Context Review (`CODING_STANDARDS.md`) & PR Bug Mining

- **Three separate PR roles**: Fresh-context reviewer finds issues (`code-review` delegate reading base-locked standards so a PR cannot weaken its own rules), author/remediation agent fixes them, and pre-existing branch rules/code owners decide merge.
- **Concise `CODING_STANDARDS.md`**:
  - State what severe failure (**Hard Violation**) means in this repo.
  - Require `file:line` evidence for behavioral claims and flag systemic patterns.
  - Note regression hotspots ("when X changes, check Y").
  - Skip lockfiles, generated code, and anything CI or linters already check.
  - **Cap low-severity Judgement Calls / nits (e.g., max 5)** and bound remediation rounds (max 2) so review-fix loops do not churn indefinitely.
- **Historical bug mining**: Inspect review comments and reverts on the last ~50 merged PRs via `gh` (read-only). For every problem recurring in `>= 2` PRs not yet covered by CI or `CODING_STANDARDS.md`, propose a test or lint rule first, or one concise line in `CODING_STANDARDS.md` only if no mechanical check can catch it.

## 7. Execution-Surface Parity Matrix (Antigravity + T3 Code)

Guardrails do not load uniformly across every runner in T3 Code; audit against this matrix so critical invariants never depend on a single layer:

| Mechanism | Local Antigravity thread | Delegated child (non-Antigravity, e.g., `pi` / linked host) | PR merge / CI |
| --- | --- | --- | --- |
| Repo root instructions (`AGENTS.md`, `CODING_STANDARDS.md`) | Yes | Yes | Reference only |
| Antigravity hooks (`~/.gemini/config/hooks.json`) | Yes | No (unless same Antigravity config on host) | No |
| Repo `.githooks/` (pre-commit) | Yes (when `core.hooksPath` set) | Yes (when configured in clone/worktree) | No |
| PR CI + `CODEOWNERS` + branch protection | At PR time | At PR time | Yes |

Always backstop critical safety and correctness invariants in PR CI, `CODEOWNERS`, and branch protection—the only layer guaranteed across every provider, worktree, and linked machine.
