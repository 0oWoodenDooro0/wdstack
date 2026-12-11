#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GEMINI_CFG="$HOME/.gemini/config"
AGENTS_DIR="$HOME/.agents"
DRY_RUN=0

if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=1
fi

BACKUP_DIR="$GEMINI_CFG/.backup-$(date +%Y%m%d-%H%M%S)"
BACKED_UP=0

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

link_item() {
  local src="$1"
  local dst="$2"

  if [[ -L "$dst" ]]; then
    local current
    current="$(readlink "$dst")"
    if [[ "$current" == "$src" ]]; then
      printf 'ok (already linked): %s -> %s\n' "$dst" "$src"
      return 0
    fi
    run_cmd rm "$dst"
  elif [[ -e "$dst" ]]; then
    if [[ "$BACKED_UP" -eq 0 ]]; then
      run_cmd mkdir -p "$BACKUP_DIR"
      BACKED_UP=1
    fi
    printf 'backup: %s -> %s/\n' "$dst" "$BACKUP_DIR"
    run_cmd mv "$dst" "$BACKUP_DIR/"
  fi

  run_cmd mkdir -p "$(dirname "$dst")"
  run_cmd ln -s "$src" "$dst"
  printf 'linked: %s -> %s\n' "$dst" "$src"
}

echo "Installing wdstack from: $REPO_DIR"

link_item "$REPO_DIR/skills"          "$GEMINI_CFG/skills"
link_item "$REPO_DIR/rules"           "$GEMINI_CFG/rules"
link_item "$REPO_DIR/hooks"           "$GEMINI_CFG/hooks"
link_item "$REPO_DIR/hooks.json"      "$GEMINI_CFG/hooks.json"
link_item "$REPO_DIR/friction-log.md" "$GEMINI_CFG/friction-log.md"

link_item "$GEMINI_CFG/skills"        "$AGENTS_DIR/skills"
link_item "$REPO_DIR/skill-lock.json" "$AGENTS_DIR/.skill-lock.json"
link_item "$REPO_DIR/sync.py"         "$HOME/.local/bin/wdstack-sync"

if [[ -d "$REPO_DIR/.git" ]]; then
  run_cmd git -C "$REPO_DIR" config core.hooksPath .githooks
  printf 'git hooksPath configured: %s/.githooks\n' "$REPO_DIR"
fi

if [[ "$BACKED_UP" -eq 1 ]]; then
  echo "Previous files backed up to: $BACKUP_DIR"
fi

echo ""
echo "Note: T3 MCP configs are NOT symlinked directly so plaintext keys are never committed."
echo "Use: python3 \"$REPO_DIR/sync-mcp.py\" export   # snapshot sanitized T3 MCP configs into repo"
echo "Use: python3 \"$REPO_DIR/sync-mcp.py\" apply    # merge T3 MCP definitions into local T3 settings"
