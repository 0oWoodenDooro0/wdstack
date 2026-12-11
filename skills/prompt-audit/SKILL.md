---
name: prompt-audit
description: "Audit project and global agent rules, skills, and harness structures (AGENTS.md, CLAUDE.md, hooks, delegation/review gates) for prompt debt, obsolete model-gap patches, cross-file conflicts, and progressive disclosure opportunities. Use when asked to audit, slim, unhobble, or recalibrate agent prompts, rules, skills, or harness hooks."
disable-model-invocation: true
---

# Prompt Audit

Prune prompt debt and obsolete harness structure from agent rules, skills, and hooks; resolve cross-file conflicts; and move occasional procedures behind progressive-disclosure pointers while preserving hidden project invariants and completion gates.

Consult the `writing-for-agents` skill when refining context pointers, leading words, or information hierarchy. Track audit progress in scratch notes rather than `update_steps`.

## Phase 1: Inventory & Ground-Truth Verification

1. **Scan project scope**: Locate `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.github/copilot-instructions*`, `.claude/`, `.agents/`, `skills/`, and any agent/standards docs (`CODING_STANDARDS.md`, `CONTRIBUTING.md`, `docs/agents/`).
2. **Scan global scope & harness structure**: Check user-level rules, skills, and harness hooks (e.g., `~/.gemini/config/rules/`, `~/.gemini/config/skills/`, `~/.gemini/config/hooks.json`, `~/.gemini/config/hooks/`). Distinguish unmodified third-party skills from customized or project-polluted ones.
3. **Gather empirical evidence**: Read `/home/user/.gemini/config/friction-log.md` (and repo `docs/agents/friction-log.md` if present) and run `python3 /home/user/.gemini/config/skills/retro/scripts/analyze_transcripts.py --last 15` when auditing global harness effectiveness so findings are grounded in observed friction, delegate overhead, and token trends.
4. **Verify claims against the repo**: Cross-check doc statements against build manifests (`settings.gradle.kts`, `package.json`), CI workflows, git hooks, automated guardrail tests, and recent git history for rule files so stale paths, non-existent modules, and already-automated checks are caught empirically.

**Completion criterion**: Full inventory of project/global prompt and harness files, empirical telemetry/friction loaded (when available), and factual claims verified against ground truth.

## Phase 2: Classify Every Rule

Evaluate each rule file line by line into four buckets:

### 1. Delete
- **Reasoning filler**: Instructions to "think step by step" or "reason carefully" (modern reasoning models think natively).
- **Vague quality admonitions**: Unverifiable directives like "ensure high quality", "be thorough", or "double-check everything".
- **Environment & stale caches**: Directory trees, obvious framework/language names, and CLI behavior the model observes directly—especially outdated module names or dead paths that actively mislead.
- **Rigid micro-style bans**: Arbitrary limits like "no comments" or "max 1-line comments"; replace with one shared rule: *"Keep new code and comments consistent with the surrounding codebase."*
- **Boosters & obsolete model-gap patches**: Uppercase effort boosters (`MUST`, `IMPORTANT`, `CRITICAL`, `NEVER`) that substitute for model effort/tier parameters, verification rituals ("double-check everything"), and hooks or mandatory sub-agent steps patching gaps newer models no longer exhibit.
- **Sediment & duplicates**: Setup-wizard instructions ("Edit this table..."), dead feature branches (`flag: no` followed by `when yes...`), accidentally committed system/harness docs, rules duplicated from the active harness prompt, and mechanical rules already enforced by linters/tests.

### 2. Resolve Conflicts, Sharpen & Recalibrate Harness
- **Cross-file & hook contradictions**: Flag instructions that fight each other or collide with active hooks (e.g., a skill asking for `update_steps` while a rule/hook denies it, or a cleanup command blocked by a safety hook). Propose concrete resolution options with clear trigger conditions.
- **Goal + rationale over fixed scripts**: For rules worth keeping, state **when they apply and why**. Replace rigid step-by-step prescriptions with goal + completion criteria unless exact step order or completeness truly matters.
- **Harness gate calibration (especially after model upgrades)**: Audit `hooks.json` guardrails, mandatory sub-agent delegation (e.g., compulsory research specialists), and review thresholds (`code-review`, `default-coding-loop`) against observed token/turn cost and friction—flag gates that add cost without improving outcomes.
- **Vague-but-necessary checks**: Rewrite into observable commands and outcomes (e.g., exact test command, quiet/failure flags, and exit gate).
- **Negations**: Reframe prohibitions as positive target behavior unless a hard guardrail requires a ban.

### 3. Disclose Progressively (Skill Extraction)
- Move occasional, multi-step SOPs (release checklists, issue-tracker/API workflows, deep debugging guides) out of always-loaded root docs behind one-line context pointers or on-demand skills.
- Keep **global** skills stack-agnostic: replace hardcoded project build/test/container commands in global skills with pointers to the target repo's `AGENTS.md`.

### 4. Strictly Keep
- **Hidden invariants & gotchas**: Business logic, API quirks, cache eviction rules, payload/chunking limits, forbidden packages, and version pins not inferable from code alone.
- **Definition of Done & safety boundaries**: Exact inner-loop, pre-PR, and CI-parity commands, plus explicit conditions requiring human confirmation.

**Completion criterion**: Every audited line/section is assigned to Delete, Conflict/Rewrite, Disclose, or Keep with concrete evidence.

## Phase 3: Report & Preview Unified Diff (Read-Only Gate)

**Present the full audit report and Unified Diff before modifying any file.** Include:

1. **Scope**: Project and global files inspected.
2. **Deletions**: File, exact line/quote, and deletion reason.
3. **Conflicts, Rewrites & Harness Recalibration**: Cross-file/hook conflicts with resolution options, Before -> After for sharpened rules, and any hook/delegation/review-gate recalibration candidates backed by friction or transcript data.
4. **Skill Extractions**: Occasional SOPs to extract (with proposed trigger description) and repo-specific rules to decouple from global skills.
5. **Retained Core Rules**: Explicit summary of kept gotchas, invariants, and DoD so the user can confirm nothing vital was dropped.
6. **Unified Diff**: Complete patch grouped into **Project Scope** and **Global Scope** (if global changes are proposed).

Confirm before editing using `ask_question` when multiple approval scopes exist (e.g., `(Recommended) Apply Project + Global`, `Apply Project-only`, `Cancel / revise`), or a brief plain-text confirmation for a single-scope yes/no check.

**Completion criterion**: Report and Unified Diff delivered; zero files modified prior to explicit user approval.

## Phase 4: Apply & Verify

After explicit approval:
1. Apply only the approved patch scope.
2. Verify there are no dangling pointers or stale references (`rg` for removed paths/terms), inspect `git status` / `git diff --stat`, and run the repo's mechanical/doc guardrail checks if applicable.

**Completion criterion**: Approved edits applied cleanly, stale references absent, and verification results reported accurately.
