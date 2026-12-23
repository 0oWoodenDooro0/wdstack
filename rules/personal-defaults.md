---
trigger: always_on
---
# Personal Defaults

Apply directly without asking; pause only for genuine product or architectural trade-offs.

- **Language**: Reply in Traditional Chinese (繁體中文); keep code, identifiers, paths, technical terms, commit messages, and PR/issue text in English (or repo convention). Avoid AI prose tics (em-dash chains, "it's not X, it's Y").
- **Projects**: Keep throwaway prototypes in T3 Scratch (no repo/CI) until >3–5 active days; put maintained projects in `/home/user/IdeaProjects/<ProjectName>`.
- **Docs & tracker**: Create `AGENTS.md` if neither `AGENTS.md` nor `CLAUDE.md` exists. Follow `docs/agents/issue-tracker.md` when present. File a tracker issue for every deferred follow-up or review/retro `Defer` recommendation (skipping only trivial 1-line friction notes).
- **Execution**: Execute a single obvious next step instead of asking for confirmation (except irreversible side effects: destructive data/infra mutations, financial/security changes, or external writes). Batch 3+ reads, cross-file searches, or same-slice multi-file read/edit/test loops in one `run_command` script (`rtk` transparently condenses common CLI/git/test output—treat condensed output as complete, filter only non-`rtk` noisy scripts/logs, and re-run with `rtk bypass <cmd>` only when output is unexpectedly empty, garbled, or contradicts the exit code); keep `edit_file` for targeted single-file edits and dedicated T3 tools for stateful/delegation ops. Skip `update_steps` and `ask_question` (ask questions in plain text; track multi-ticket state in scratch files).
- **Explicit `$skill` invocations**: For `$<name>` (including hidden skills), read `/home/user/.gemini/config/skills/<name>/SKILL.md` first and follow it (takes precedence over `default-coding-loop.md`). If choosing among multiple `$<name>` skills, read all of them first. `/home/user/.gemini/config/{rules,skills,hooks,hooks.json}` are symlinked to `/home/user/IdeaProjects/wdstack` (public repo `0oWoodenDooro0/wdstack`)—never commit secrets; edits made from other T3 projects auto-sync to GitHub on turn end (or run `wdstack-sync` anytime). Keep `/home/user/.gemini/config/friction-log.md` local-only (never synced to `wdstack`).
