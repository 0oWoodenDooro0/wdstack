# AGENTS.md — wdstack

`wdstack` is a **public** repository (`0oWoodenDooro0/wdstack`) tracking personal AI coding agent skills, always-on rules, lifecycle hooks, and sanitized MCP server configs.

## Hard Safety Rules

- **Public repo**: Never commit API keys, OAuth tokens, cookies, `.env` files, personal emails, or internal/private project secrets.
- **Keep `.githooks/pre-commit` enabled** (`git config core.hooksPath .githooks`); never bypass with `--no-verify`.
- **Friction log stays template-only**: Keep `friction-log.md` in this repo as the clean default template with no project-specific entries. `~/.gemini/config/friction-log.md` is a local-only file (never symlinked or synced).
- **MCP configs stay sanitized**: Do not symlink `~/.t3/userdata/settings.json` into this repo. Always update `mcp/t3-mcp-servers.json` via `python3 sync-mcp.py export`.

## Layout & Verification

- `skills/`, `rules/`, `hooks/`, `hooks.json` are symlinked into `~/.gemini/config/` by `./install.sh` (`friction-log.md` is seeded locally on first install and never symlinked).
- After editing scripts, verify:
  - `bash -n install.sh && ./install.sh --dry-run`
  - `python3 -m py_compile sync.py sync-mcp.py doctor.py .githooks/pre-commit hooks/*.py tests/*.py`
  - `python3 -m unittest discover -s tests -v`
  - `python3 doctor.py`
  - `python3 sync.py --dry-run`
