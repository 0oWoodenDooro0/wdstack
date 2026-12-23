---
name: retro
description: "Conduct a retrospective on a coding session."
disable-model-invocation: true
---

The user has asked for a **retrospective**. You are suggesting improvements to the coding agent's **environment** to improve future runs.

## Steps

1. Read the `writing-for-agents` skill only when proposing or applying edits to a skill, rule, or `AGENTS.md`.

2. Read the primary sources for the session the user specifies. Run `python3 /home/user/.gemini/config/skills/retro/scripts/analyze_transcripts.py --session <id>` (or `--last 15` for cross-session trends) to capture objective user/planner turn count, Turn-1 prompt tokens, cache hit rate, tool-call mix, delegate count, and skills-read telemetry before digging into raw logs. If the user doesn't specify a session, default to the current one. Also read `/home/user/.gemini/config/friction-log.md` (and repo-local `docs/agents/friction-log.md` if present); cluster repeated cross-session friction entries and rank recurring patterns (`>= 2` occurrences) higher than one-off annoyances. For cross-session or project-level retros, also scan recent `git log` for reverts or post-merge hotfixes (revert rate = slop meter); if reverts are climbing, prioritize **Automated checks** before expanding parallelism or adding prompt rules.

3. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Domain drift (`GLOSSARY.md` / `docs/adr/`)**: did implementation or debugging uncover conflicting terminology, implicit invariants, or an outdated ADR? Update `GLOSSARY.md` or record/revise the ADR (via `domain-modeling`) rather than stuffing domain rules into `AGENTS.md`. _Use when_ the agent misnamed a domain concept or relied on a stale design assumption.
- **Automated checks**: are there automated checks that could catch errors the agent made? Linting, typing, tests, filesystem linters? Read the repo's own check command first (its `package.json`/build-tool `lint`/`check` scripts, its CI workflow), so a check that already exists but sits unwired or silently broken is the finding, not a reinvention. A repo with no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command) is itself a finding: an un-linted repo is a standing missed opportunity, not a neutral default. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no guardrail at all.
- **Coding standards**: should the **reviewer agent** be given a new rule to enforce? Should an existing rule be removed or clarified? Classify the violation first: a **mechanical** one (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a deterministic check, full stop: a custom rule in the repo's own linter, a new pre-commit hook, or a new CI job, whichever the repo's language and existing guardrail make cheapest. Default to building the check over writing the rule. Reserve `CODING_STANDARDS.md` for genuine **judgement calls** (cross-file consistency, "matches the surrounding style," anything no guardrail could ever substitute for). _Use when_ the reviewer agent failed to catch a mistake.
- **Global AGENTS.md**: are there any steering instructions that should be moved to coding standards (or automated checks) instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Check `rtk gain` (when `rtk` is installed) for shell token savings and noisy commands that bypassed compression. Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **Effort & tiering before new rules**: When output looked shallow or missed subtle edge cases, check whether raising `thought_level` or model tier (`delegation-routing.md`) solves it before adding permanent prompt instructions. _Use when_ a failure stemmed from under-thinking rather than missing repo knowledge.
- **No-ops & subtract-first**: look for instructions in steering files or global skills that don't modify the agent's behavior, duplicate another file, or belong in a repo-specific linter/doc rather than a global skill. Prefer deleting or replacing rules over net-new additions.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing dev server logs, readonly access to third-party services. _Use when_ a crucial piece of information was not available to the agent.

4. Present these candidates to the user, in order of severity.
5. After applying approved fixes or filing follow-up issues, prune resolved entries from `/home/user/.gemini/config/friction-log.md` (and repo-local `docs/agents/friction-log.md` if present, deleting the repo file if empty) and append any newly deferred minor friction or preference to `/home/user/.gemini/config/friction-log.md` as a single line (`- YYYY-MM-DD | <project|global> | <category> | <one-line friction & file/command>`).

## Reference

### Implementation vs Review

Remember that all work goes through two stages: implementation and review. The implementation agent has the most **context pressure**. They are responsible for exploration, writing code, and debugging failures.

The review agent has the least context pressure - it receives a diff, so no exploration needed. It often does not need to write code or debug.

This means that the review agent should be responsible for imposing coding standards, not the implementation agent.

### Files

You have access to several files in the repo:

- `CLAUDE.md`/`AGENTS.md`: these files are pushed to the context window of any agent working in this repo. They should be used incredibly sparingly, usually only for **navigation pointers** to other files.
- `CODING_STANDARDS.md`: this file is read during review, not implementation. Add **navigation pointers** to docs folders if the standards file gets more than 1,000 lines long.
- Docs: use docs as references files, pointed to by other files. Look for existing docs before writing new ones.
- Skills: use skills for docs (since their description goes into the agent's context window), or for user-invoked commands. Follow the advice in the `writing-for-agents` skill.

### Empirical A/B Skill Checks (Optional)

Before making a major new workflow rule, hook, or skill permanent, validate both **quality** and **cost** with a minimal blind A/B check:
1. Run the same representative task with `skill-off` vs `skill-on` under identical model, `thought_level`, and starting commit.
2. **Quality (blind judge)**: Strip identifying labels into anonymous outputs and have a fresh reviewer score each pair twice with A/B order swapped.
3. **Cost & efficiency**: Run `python3 /home/user/.gemini/config/skills/retro/scripts/analyze_transcripts.py --session <id>` on both runs to compare planner turns, output tokens, uncached/cached input tokens, and delegate count.
4. **Decision**: Keep the rule only when it clearly improves quality without disproportionate token/turn overhead; drop or slim it when accuracy is flat while cost rises.
