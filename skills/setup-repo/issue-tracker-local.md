# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files in `.scratch/`.

- **Tracker key format**: `.scratch/<feature-slug>/issues/<NN>-<slug>.md`
- **Default PR base branch**: `main` _(update during setup, or `N/A` if this repo has no remote)_

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `**Status:**` line near the top of each issue file (see `docs/agents/triage-labels.md` for role strings; use `done` or `closed` when completed)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## Blocking edges & task graphs

Used by `$to-tickets` and `$implement-spec`:

- **Blocking**: a `**Blocked by:**` line near the top listing prerequisite ticket numbers/titles, or `None (can start immediately)`.
- **Frontier check**: a ticket is unblocked when every file it lists under `Blocked by` has `**Status:** done` (or `closed`).

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.
