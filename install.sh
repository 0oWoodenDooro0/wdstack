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

seed_local_file() {
  local src="$1"
  local dst="$2"

  if [[ -L "$dst" ]]; then
    local current
    current="$(readlink "$dst")"
    if [[ "$current" == "$src" ]]; then
      printf 'detach (convert symlink to local file): %s\n' "$dst"
      if [[ "$DRY_RUN" -eq 0 ]]; then
        local tmp
        tmp="$(mktemp)"
        cp -L "$dst" "$tmp"
        rm "$dst"
        mv "$tmp" "$dst"
        chmod 644 "$dst"
      else
        printf '[dry-run] convert symlink %s into local copy\n' "$dst"
      fi
      return 0
    fi
  fi

  if [[ -e "$dst" ]]; then
    printf 'ok (local file kept, not synced): %s\n' "$dst"
    return 0
  fi

  run_cmd mkdir -p "$(dirname "$dst")"
  run_cmd cp "$src" "$dst"
  printf 'seeded local file from template: %s\n' "$dst"
}

echo "Installing wdstack from: $REPO_DIR"

link_item "$REPO_DIR/skills"          "$GEMINI_CFG/skills"
link_item "$REPO_DIR/rules"           "$GEMINI_CFG/rules"
link_item "$REPO_DIR/hooks"           "$GEMINI_CFG/hooks"
link_item "$REPO_DIR/hooks.json"      "$GEMINI_CFG/hooks.json"
seed_local_file "$REPO_DIR/friction-log.md" "$GEMINI_CFG/friction-log.md"

link_item "$GEMINI_CFG/skills"        "$AGENTS_DIR/skills"
link_item "$REPO_DIR/sync.py"         "$HOME/.local/bin/wdstack-sync"

if command -v rtk >/dev/null 2>&1 && command -v pi >/dev/null 2>&1; then
  PI_RTK_EXT="$HOME/.pi/agent/extensions/rtk.ts"
  if [[ -f "$PI_RTK_EXT" ]]; then
    printf 'ok (already installed): %s\n' "$PI_RTK_EXT"
  else
    run_cmd env RTK_TELEMETRY_DISABLED=1 rtk init --agent pi --global --auto-patch
    printf 'installed Pi rtk extension: %s\n' "$PI_RTK_EXT"
  fi
elif ! command -v rtk >/dev/null 2>&1; then
  echo "Note: optional rtk CLI not found; Antigravity t3-rtk-rewrite hook will fail open until rtk is installed."
fi

if [[ -d "$REPO_DIR/.git" ]]; then
  run_cmd git -C "$REPO_DIR" config core.hooksPath .githooks
  printf 'git hooksPath configured: %s/.githooks\n' "$REPO_DIR"
fi

if [[ "$BACKED_UP" -eq 1 ]]; then
  echo "Previous files backed up to: $BACKUP_DIR"
fi

echo ""
echo "Note: friction-log.md is kept local-only (seeded from template, never synced to repo)."
echo "Note: T3 MCP configs are NOT symlinked directly so plaintext keys are never committed."
echo "Use: python3 \"$REPO_DIR/sync-mcp.py\" export   # snapshot sanitized T3 MCP configs into repo"
echo "Use: python3 \"$REPO_DIR/sync-mcp.py\" apply    # merge T3 MCP definitions into local T3 settings"
