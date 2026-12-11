#!/usr/bin/env python3
"""Sync local wdstack changes (and sanitized T3 MCP config) to GitHub safely."""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
LOCK_PATH = Path("/tmp/wdstack-sync.lock")
LOG_PATH = Path.home() / ".t3" / "userdata" / "logs" / "wdstack-sync.log"
T3_SETTINGS = Path.home() / ".t3" / "userdata" / "settings.json"
T3_MCP_OUT = REPO_DIR / "mcp" / "t3-mcp-servers.json"

sys.path.insert(0, str(REPO_DIR))
import importlib.util  # noqa: E402


def _load_sync_mcp():
    spec = importlib.util.spec_from_file_location("sync_mcp", REPO_DIR / "sync-mcp.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def log(msg: str, quiet: bool = False) -> None:
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    if not quiet:
        print(line)


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO_DIR), *args],
        capture_output=True,
        text=True,
        check=check,
    )


def summarize_changes(porcelain: str) -> str:
    areas: list[str] = []
    seen: set[str] = set()
    for raw in porcelain.splitlines():
        if len(raw) < 4:
            continue
        path = raw[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip('"')
        parts = path.split("/")
        if parts[0] == "skills" and len(parts) >= 2:
            label = f"skill:{parts[1]}"
        elif parts[0] in ("rules", "hooks", "mcp"):
            label = parts[0]
        elif path in ("hooks.json", "friction-log.md", "skill-lock.json"):
            label = Path(path).stem
        else:
            label = parts[0]
        if label not in seen:
            seen.add(label)
            areas.append(label)
    if not areas:
        return "config"
    if len(areas) > 4:
        return ", ".join(areas[:4]) + f" (+{len(areas) - 4})"
    return ", ".join(areas)


def export_t3_mcp_if_changed() -> bool:
    if not T3_SETTINGS.is_file():
        return False
    sync_mcp = _load_sync_mcp()
    t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
    sanitized = sync_mcp.sanitize_t3_servers(t3_data.get("mcpServers", {}))
    rendered = json.dumps(sanitized, indent=2) + "\n"
    existing = T3_MCP_OUT.read_text(encoding="utf-8") if T3_MCP_OUT.is_file() else ""
    if rendered != existing:
        T3_MCP_OUT.parent.mkdir(parents=True, exist_ok=True)
        T3_MCP_OUT.write_text(rendered, encoding="utf-8")
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Commit and push wdstack updates to GitHub")
    parser.add_argument("-m", "--message", help="Custom git commit message")
    parser.add_argument("--source", default="", help="Originating project name for auto commit message")
    parser.add_argument("--auto", action="store_true", help="Non-interactive auto-sync mode (only runs on clean main branch)")
    parser.add_argument("--no-mcp", action="store_true", help="Skip exporting sanitized T3 MCP config")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be synced without committing/pushing")
    args = parser.parse_args()

    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)

        branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        git_dir = Path(git("rev-parse", "--git-dir").stdout.strip())
        if not git_dir.is_absolute():
            git_dir = REPO_DIR / git_dir
        in_progress = any(
            (git_dir / marker).exists()
            for marker in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD")
        )
        if args.auto and (branch != "main" or in_progress):
            log(f"SKIP auto-sync: branch={branch!r}, in_progress={in_progress}", quiet=args.auto)
            return 0

        if not args.no_mcp:
            try:
                mcp_updated = export_t3_mcp_if_changed()
                if mcp_updated:
                    log("Updated mcp/t3-mcp-servers.json from T3 settings", quiet=args.auto)
            except Exception as exc:
                log(f"WARN: T3 MCP export failed: {exc}", quiet=args.auto)

        porcelain = git("status", "--porcelain").stdout
        ahead_proc = git("rev-list", "--count", "origin/main..HEAD", check=False)
        ahead = int(ahead_proc.stdout.strip() or "0") if ahead_proc.returncode == 0 else 0

        if not porcelain.strip() and ahead == 0:
            if not args.auto:
                log("Already up to date (nothing to sync).")
            return 0

        summary = summarize_changes(porcelain)
        if args.message:
            commit_msg = args.message
        else:
            src_suffix = f" [from {args.source}]" if args.source else ""
            commit_msg = f"chore(sync): update {summary}{src_suffix}"

        if args.dry_run:
            log(f"[dry-run] branch={branch}, ahead={ahead}, commit_msg={commit_msg!r}")
            if porcelain.strip():
                print(porcelain.rstrip())
            return 0

        if porcelain.strip():
            git("add", "-A")
            commit_proc = git("commit", "-m", commit_msg, check=False)
            if commit_proc.returncode != 0:
                err = (commit_proc.stderr or commit_proc.stdout).strip()
                log(f"ERROR: git commit failed (pre-commit hook or git error): {err}", quiet=False)
                return commit_proc.returncode
            log(f"Committed: {commit_msg}", quiet=args.auto)

        pull_proc = git("pull", "--rebase", "--autostash", "origin", branch, check=False)
        if pull_proc.returncode != 0:
            err = (pull_proc.stderr or pull_proc.stdout).strip()
            log(f"ERROR: git pull --rebase failed: {err}", quiet=False)
            return pull_proc.returncode

        push_proc = git("push", "origin", branch, check=False)
        if push_proc.returncode != 0:
            err = (push_proc.stderr or push_proc.stdout).strip()
            log(f"ERROR: git push failed: {err}", quiet=False)
            return push_proc.returncode

        log(f"Pushed {branch} to origin ({summary})", quiet=args.auto)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
