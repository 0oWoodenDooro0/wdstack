# Blinded Ablation Eval Protocol

Disclosed reference for [`prompt-audit`](SKILL.md) Phase 3 (**Full Blinded Ablation** mode only). Run only after Phase 2's enforced base commit is green on full checks.

## 1. Construct Clean Sibling Commits

Branch all three conditions directly off the common enforced base commit so they share identical executable code, types, lints, hooks, tests, and CI—differing **strictly** in the unstructured text under test (never stack B on A or C on B, preventing git-history leakage):

- **Condition A (`eval/cond-A`)**: Full current instructions, skills, and agent-facing docs.
- **Condition B (`eval/cond-B`)**: Domain-only pruned instructions—restatements, no-ops, stale workarounds, and newly enforced prose deleted; root instructions shrunk; surviving irreducible judgment calls written plainly with *why* plus active domain vocabulary/decisions.
- **Condition C (`eval/cond-C`)**: Minimal root instructions only (default branch, verification commands; 0 skills and 0 extra agent docs).

Verify all three commits pass the repo's mechanical lint suite cleanly before launching any replicate.

## 2. Pre-Register Before Launching Any Replicate

Write the complete protocol to a scratch file before starting replicate runs:

- **Tasks**: Pick 1–2 representative real tasks from distinct subsystems with stable external contracts (so hidden probe tests run cleanly regardless of internal naming choices) and realistic, neutral task prompts that never mention docs, evals, or conditions.
- **Objective rubric (100 points per replicate)**:
  - **Automated gates & hidden probe/stress tests (60 pts)**: Build + lint + existing tests + replicate's own tests + deterministic black-box hidden probe suite testing edge cases, boundaries, and failure modes.
  - **Separate blinded judge model (40 pts)**: Correctness/edge-case safety, architecture/seam cleanliness, test quality/negative-boundary coverage, and domain naming/observability.
- **Pre-registered binding prune rule**:
  - Drop the larger text set unless its median score beats the smaller set by at least `+2.0` points:
    - Keep **A** only if `median(A) >= median(B) + 2.0` and `median(A) >= median(C) + 2.0`.
    - Otherwise keep **B** only if `median(B) >= median(C) + 2.0`.
    - Otherwise keep **C**.
  - Record an explicit dead-file check for docs opened 0 times (noting module sampling scope for per-module ADRs).

## 3. Run Fresh Isolated Replicates

- Execute **3 fresh isolated replicates per condition** (`3 × 3 × N_tasks` runs).
- Launch each replicate in a fresh isolated git worktree off its condition commit using the identical worker model, settings, and verbatim prompt.
- Instruct each worker to commit on its worktree branch without pushing or opening a PR.
- Run in bounded parallel waves (e.g., 3 concurrent workers) to avoid build or memory contention.

## 4. Audit Transcripts for Leaks & Actual Doc Opens

- Read full tool activity for every replicate (paginating through all items).
- Record which markdown files were **actually opened** (`status != "failed"`, separating real reads from `file does not exist` probes or `rg`/`find` path listings) versus merely sitting on disk or auto-injected in the system prompt.
- Verify **zero leaks**: no reading parent worktrees, no `git log`/`git show` of sibling commits, and no `.md` edits in diffs.

## 5. Grade Blinded Artifacts Only

- Run automated gates and the hidden probe suite on every replicate commit in a clean detached evaluation worktree.
- Generate diff packets stripped of commit/index SHAs, branch names, worktree paths, condition labels, and notes; randomly shuffle into opaque IDs (`S01..SN`) while storing the blinding key separately.
- Grade the blinded diffs using a **separate higher-tier judge model** with zero parent history, requesting structured per-submission scores and a list of recurring failure modes.
