---
name: setup-repo
description: "Bootstrap a repo for the wdstack engineering workflow: AGENTS.md commands & pointers, issue tracker, triage labels, domain docs, and CODING_STANDARDS.md."
disable-model-invocation: true
---

# Setup Repo

Bootstrap the per-repo configuration assumed by the `wdstack` workflow (`$autopilot`, `$ship`, `$implement`, `$implement-spec`, `$to-spec`, `$to-tickets`, `$triage`, `$code-review`, `$grill-with-docs`, `$domain-modeling`, `$retro`):

- **Root doc (`AGENTS.md`)**: verified test/pre-PR commands and sparse navigation pointers
- **Issue tracker (`docs/agents/issue-tracker.md`)**: tracker key format, default PR base branch, CRUD commands, and blocking-edge conventions
- **Triage labels (`docs/agents/triage-labels.md`)**: canonical role mapping for `$triage`, `$to-spec`, and `$to-tickets`
- **Domain docs (`docs/agents/domain.md`)**: `GLOSSARY.md` / `GLOSSARY-MAP.md` and `docs/adr/` layout and consumer rules
- **Review standards (`CODING_STANDARDS.md`)**: Hard Violation vs Judgement Call criteria read by `$code-review` and `default-coding-loop.md`

Explore first, auto-apply unambiguous defaults, ask only on genuine conflicts or custom choices, then write.

## Process

### 1. Explore

Batch-inspect the repo in one read-only command. Read what exists; don't guess:

- **Git & remote**: `git remote -v`, default branch (`git symbolic-ref refs/remotes/origin/HEAD` or `main`/`master`), and `git config --get core.hooksPath`
- **Root agent/review docs**: `AGENTS.md` (check for existing `## Workflow & Docs` or legacy `## Agent skills` blocks), `CODING_STANDARDS.md`, `docs/CODING_STANDARDS.md`, `CONTRIBUTING.md`, `DESIGN.md`
- **Domain & tracker state**: `GLOSSARY.md`, `GLOSSARY-MAP.md`, `docs/adr/`, `src/*/docs/adr/`, `docs/agents/`, `.scratch/`
- **Build, test, lint & CI configs**: `package.json`, `pyproject.toml`, `build.gradle*`, `Cargo.toml`, `go.mod`, `Makefile`, `scripts/check.sh`, `.github/workflows/*`, `.gitlab-ci.yml`, `.githooks/`, `.github/CODEOWNERS`
- **Monorepo signals**: `pnpm-workspace.yaml`, `workspaces` in `package.json`, multi-module `settings.gradle*`, or populated `packages/*/src/`
- **Installed skills**: whether `triage` is installed alongside this skill (decides whether Section B runs)

### 2. Resolve defaults (ask only on conflicts)

Determine every section from exploration first:

- **Section A (Issue tracker & PR base branch)**:
  - GitHub remote → **GitHub** (`gh` CLI); GitLab remote → **GitLab** (`glab` CLI); no remote → **Local markdown** (`.scratch/<feature-slug>/`).
  - Fill in the detected default PR/MR base branch (`main` / `master`). Leave "PRs/MRs as a request surface" **off**.
  - Ask only if the remote is unrecognized or the user requested another tracker (Jira, Linear, etc.).
- **Section B (Triage labels)**:
  - Skip if `triage` is not installed.
  - Otherwise check existing remote labels (`gh label list` / `glab label list`). Auto-apply the five canonical state roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) unless the tracker already uses conflicting custom triage labels.
- **Section C (Domain docs)**:
  - Default to **single-context** (`GLOSSARY.md` + `docs/adr/` at root) without asking; only ask about **multi-context** (`GLOSSARY-MAP.md`) when monorepo signals exist.
  - Never pre-create empty `GLOSSARY.md` or `docs/adr/` directories (they are created lazily by `$domain-modeling`).
- **Section D (Review standards)**:
  - If `CODING_STANDARDS.md`, `docs/CODING_STANDARDS.md`, or a `CONTRIBUTING.md` with review standards already exists, preserve it untouched and point to it.
  - Otherwise scaffold a lean `CODING_STANDARDS.md` at the repo root tailored to the detected stack.
- **Root doc**:
  - Edit `AGENTS.md` if it exists, else create `AGENTS.md`.

If every section resolved cleanly, proceed straight to Step 3. If any branch genuinely needs user input, batch all unresolved choices into **one** concise round with recommended answers, then proceed to Step 3.

### 3. Write

Keep `AGENTS.md` spare—context load is paid on every turn. Only record verified commands and navigation pointers; never copy file trees or restate obvious config files.

1. **Update the root doc**:
   - If a `## Workflow & Docs` or legacy `## Agent skills` block exists, update it in-place (upgrading `## Agent skills` to `## Workflow & Docs`) without overwriting surrounding user sections.
   - If the root doc does not already list verification commands and exploration found real commands in repo build/CI configs, add a concise `## Verification` block listing:
     - **Targeted test command** (fast narrow loop for `$tdd` / `$implement`)
     - **Pre-PR / CI-parity check command** (full check run once by `$ship` / `$implement` before pushing; note if a git hook already runs part of it)
     - **Git hooks** (only if `.githooks/` exists: `git config core.hooksPath .githooks`)
     - Never invent unverified commands—omit any command not backed by repo files and report the gap in Step 4.
   - Add or update the `## Workflow & Docs` pointer block:

```markdown
## Workflow & Docs

- **Issue tracker**: <one-line summary + default PR base branch>. See `docs/agents/issue-tracker.md`.
- **Triage labels**: <one-line summary of label vocabulary>. See `docs/agents/triage-labels.md`.
- **Domain docs**: <"Single-context" or "Multi-context"> layout (`GLOSSARY.md` / `docs/adr/`). See `docs/agents/domain.md`.
- **Review standards**: Hard Violations & review rules for `$code-review`. See `CODING_STANDARDS.md`.
```

   - Omit the **Triage labels** bullet (and skip `docs/agents/triage-labels.md`) when `triage` is not installed.
   - Add a **UI design** bullet pointing to `DESIGN.md` only if `DESIGN.md` already exists in the repo (do not fabricate an empty `DESIGN.md`).
   - Optionally add a 1–2 line **High-Risk paths** note only if the repo clearly contains auth/security, payments/billing, destructive DB migrations, or infra-teardown directories.

2. **Write the repo config files** using the sibling templates in this skill folder as starting points (filling in detected repo values such as default PR base branch and stack):
   - [issue-tracker-github.md](./issue-tracker-github.md) → `docs/agents/issue-tracker.md` (GitHub)
   - [issue-tracker-gitlab.md](./issue-tracker-gitlab.md) → `docs/agents/issue-tracker.md` (GitLab)
   - [issue-tracker-local.md](./issue-tracker-local.md) → `docs/agents/issue-tracker.md` (Local markdown)
   - [triage-labels.md](./triage-labels.md) → `docs/agents/triage-labels.md` (only if `triage` is installed)
   - [domain.md](./domain.md) → `docs/agents/domain.md`
   - [coding-standards.md](./coding-standards.md) → `CODING_STANDARDS.md` (only if no standards doc exists yet)
   - For other trackers (Jira, Linear, etc.), write `docs/agents/issue-tracker.md` from the user's description covering tracker key format, default PR base branch, CRUD commands, and blocking-edge conventions.

3. **Apply remote & local wiring**:
   - When Section B ran on GitHub or GitLab, create every configured label the tracker lacks (`gh label create` / `glab label create`).
   - If `.githooks/` exists and `core.hooksPath` is unset, run `git config core.hooksPath .githooks`.

### 4. Verify & Done

- Confirm all created/updated files exist without duplicate headings, and confirm any remote label creation succeeded.
- Report:
  1. Files created/updated and the resolved defaults (tracker, PR base branch, domain layout, standards doc).
  2. Which workflow skills now read from them (`$autopilot`, `$ship`, `$implement`, `$implement-spec`, `$to-spec`, `$to-tickets`, `$triage`, `$code-review`, `$grill-with-docs`, `$domain-modeling`, `$retro`). Note that the user can edit `docs/agents/*.md` and `CODING_STANDARDS.md` directly; re-running `$setup-repo` is only needed to switch trackers or re-bootstrap.
  3. Any **Verification / Guardrail Gaps** observed during exploration (e.g., missing test/check script, CI workflow, or `.github/CODEOWNERS`), with a 1-line note that `$prompt-audit` can harden mechanical enforcement when ready.
