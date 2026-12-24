# wdstack

Personal AI coding agent harness — skills, always-on rules, safety/lint hooks, and sanitized MCP server definitions for Antigravity / T3 Code.

## Layout

```text
wdstack/
├── rules/              # Always-on agent rules (~/.gemini/config/rules)
├── skills/             # 28 engineering & workflow skills (~/.gemini/config/skills)
├── hooks/              # Lifecycle hook scripts (~/.gemini/config/hooks)
├── hooks.json          # Antigravity hook bindings (~/.gemini/config/hooks.json)
├── mcp/                # Sanitized T3 Code MCP definitions (no plaintext secrets)
│   └── t3-mcp-servers.json
├── friction-log.md     # Clean default template only (copied locally on install, never synced)
├── install.sh          # Idempotent symlink installer (+ --dry-run)
├── doctor.py           # Repo, symlink, and T3 ACP bridge health check
├── sync.py             # Safe commit + rebase pull + push (also linked as wdstack-sync)
├── sync-mcp.py         # Export/apply sanitized T3 MCP server configs
├── tests/              # Offline hook & doctor regression tests
└── .githooks/
    └── pre-commit      # Blocks accidental secret/token commits
```

## Quick Start

```bash
git clone git@github.com:0oWoodenDooro0/wdstack.git ~/IdeaProjects/wdstack
cd ~/IdeaProjects/wdstack

# Preview symlink changes first
./install.sh --dry-run

# Link skills, rules, hooks, and hooks.json (seeds local friction-log.md if missing)
./install.sh

# Optionally merge sanitized MCP server definitions into local T3 settings
python3 sync-mcp.py apply --dry-run
python3 sync-mcp.py apply
```

### Auto-Sync from Other T3 Projects

Whenever an agent in **another** T3 project updates any symlinked skill, rule, hook, or T3 MCP server config, the `Stop` hook (`hooks/stop-wdstack-sync.py`) detects the diff on turn end and launches `sync.py --auto` in the background (`~/.gemini/config/friction-log.md` stays local-only and is never synced):
- Acquires `/tmp/wdstack-sync.lock` so parallel worktrees never race on git
- Exports sanitized T3 `mcpServers` without secrets
- Commits through `.githooks/pre-commit` (secret scanner still enforced)
- Runs `git pull --rebase --autostash` and pushes to `origin/main`
- Logs to `~/.t3/userdata/logs/wdstack-sync.log`

Inside the `wdstack` project itself, auto-sync is skipped so you keep full manual git control (or run `wdstack-sync` / the `sync` project script anytime).

## What's Inside

### Rules (`rules/`)

| Rule | Purpose |
| --- | --- |
| `default-coding-loop.md` | Domain check → TDD + proof → tiered review gate (localized vs substantive/high-risk) |
| `delegation-routing.md` | Escalate-only-when-needed delegation ladder & model tiers (`Fast` / `Coding` / `Standard` / `High-reasoning`) |
| `personal-defaults.md` | Language, project placement, docs/tracker conventions, batch execution & `$skill` rules |
| `t3-background-commands.md` | Safe handling of long-running background commands in T3 Code (Antigravity ACP) |

### Hooks (`hooks/` & `hooks.json`)

| Hook | Trigger | Purpose |
| --- | --- | --- |
| `pre-tool-safety.py` | `PreToolUse` (`run_command\|read_file\|edit_file\|write_file`) | Blocks reading credential files, dangerous git bypasses (`--no-verify`, force-push guards, including `rtk`-prefixed forms), and unconfirmed edits to existing linter/formatter configs |
| `t3-rtk-rewrite` | `PreToolUse` (`run_command`) | Transparently rewrites common CLI/git/test commands via `rtk hook antigravity` (fails open if `rtk` is absent) |
| `pre-tool-update-steps.py` | `PreToolUse` (`update_steps`) | Enforces skipping live checklist UI unless explicitly requested |
| `post-edit-lint.py` | `PostToolUse` / `PreInvocation` | Runs fast syntax/lint checks after file edits |
| `stop-bg-guard.py` | `Stop` | Prevents premature turn end while background tasks are still running |
| `stop-wdstack-sync.py` | `Stop` | Auto-commits & pushes `wdstack` updates made from other T3 projects |

Runtime escape hatches: set `WDSTACK_DISABLED_HOOKS=<id1,id2>` (e.g., `config-protection`, `post-edit-lint`, or `all`) or `WDSTACK_HOOKS_ENABLED=0` to temporarily bypass hooks without editing `hooks.json`. Run `python3 doctor.py` to check symlink and T3 ACP bridge health, and `python3 -m unittest discover -s tests -v` for offline hook regression tests.

### MCP Servers (`mcp/t3-mcp-servers.json`)

| Server | Transport | Default | Notes |
| --- | --- | --- | --- |
| `context7` | HTTP (`mcp.context7.com`) | enabled | Library & SDK docs lookup (`CONTEXT7_API_KEY` set locally) |
| `stitch` | HTTP (`stitch.googleapis.com`) | disabled | Google Stitch UI design integration (`X-Goog-Api-Key` set locally) |
| `chrome-devtools` | stdio (`chrome-devtools-mcp`) | disabled | Headless Chrome DevTools inspection |

### Skills (`skills/`, 28 total)

- **Delivery & Orchestration**: `autopilot`, `ship`, `implement`, `implement-spec`, `to-spec`, `to-tickets`, `triage`, `wrapup`, `handoff`, `pr`
- **Design & Architecture**: `grilling`, `grill-with-docs`, `codebase-design`, `domain-modeling`, `improve-codebase-architecture`, `prototype`, `stitch-ui`
- **Quality & Verification**: `tdd`, `code-review`, `diagnosing-bugs`, `verify-properties`, `test-audit`, `ui-qa`
- **Meta & Learning**: `research`, `retro`, `prompt-audit`, `writing-for-agents`, `setup-matt-pocock-skills`

Several core engineering skills were originally adapted from [`mattpocock/skills`](https://github.com/mattpocock/skills).

## Security Policy

- T3 `settings.json` is intentionally **not** symlinked into this repository; only sanitized `mcpServers` are exported via `sync-mcp.py`.
- `./install.sh` activates `.githooks/pre-commit` to reject common API key/token patterns and sensitive filenames before commits.
