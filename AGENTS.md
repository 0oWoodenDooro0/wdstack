# AGENTS.md — wdstack

`wdstack` is a **public** repository (`0oWoodenDooro0/wdstack`) tracking personal AI coding agent skills, always-on rules, lifecycle hooks, and sanitized MCP server configs.

## Hard Safety Rules

- **Public repo**: Never commit API keys, OAuth tokens, cookies, `.env` files, personal emails, or internal/private project secrets.
- **Keep `.githooks/pre-commit` enabled** (`git config core.hooksPath .githooks`); never bypass with `--no-verify`.
- **MCP configs stay sanitized**: Do not symlink `~/.gemini/config/mcp_config.json` or `~/.t3/userdata/settings.json` into this repo. Always update `mcp/` via `python3 sync-mcp.py export`.

## Layout & Verification

- `skills/`, `rules/`, `hooks/`, `hooks.json`, `friction-log.md` are symlinked into `~/.gemini/config/` by `./install.sh`.
- `skill-lock.json` is symlinked to `~/.agents/.skill-lock.json`.
- After editing scripts, verify:
  - `bash -n install.sh && ./install.sh --dry-run`
  - `python3 -m py_compile sync-mcp.py .githooks/pre-commit hooks/*.py`
  - `python3 sync-mcp.py export`
