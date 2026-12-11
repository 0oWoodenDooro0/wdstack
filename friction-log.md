# Global Agent Friction & Raw Context Log

Append recurring cross-session friction, user corrections, or workflow preferences as one line each:
`- YYYY-MM-DD | <project|global> | <category> | <one-line friction or preference & file/command>`

Prune resolved entries during `$retro` or weekly harness audits.

## Entries
- 2026-12-10 | global | delegation-health | Passed `target: null` on 3 parallel worktree `delegate_task` calls in Luna #341, causing over-tiering to inherited `gemini-4-neon-high` instead of Standard `gemini-4-hydrogen/medium`
