#!/usr/bin/env python3
"""Antigravity Stop hook: auto-sync wdstack to GitHub when updated from other T3 projects."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled

REPO_DIR = Path("/home/user/IdeaProjects/wdstack").resolve()
SYNC_SCRIPT = REPO_DIR / "sync.py"
T3_SETTINGS = Path.home() / ".t3" / "userdata" / "settings.json"
T3_MCP_OUT = REPO_DIR / "mcp" / "t3-mcp-servers.json"

SENSITIVE_KEY_RE = re.compile(
    r"(?i)(key|token|secret|password|passwd|auth|cookie|credential|bearer)"
)


def is_inside_wdstack(cwd: str) -> bool:
    if not cwd:
        return False
    try:
        real = Path(cwd).resolve()
        return real == REPO_DIR or REPO_DIR in real.parents or real.name == "wdstack"
    except Exception:
        return False


def has_git_changes() -> bool:
    try:
        p = subprocess.run(
            ["git", "-C", str(REPO_DIR), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        return p.returncode == 0 and bool(p.stdout.strip())
    except Exception:
        return False


def has_t3_mcp_diff() -> bool:
    try:
        if not T3_SETTINGS.is_file() or not T3_MCP_OUT.is_file():
            return False
        t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
        servers = t3_data.get("mcpServers", {})
        for srv in servers.values():
            if not isinstance(srv, dict):
                continue
            transport = srv.get("transport")
            if not isinstance(transport, dict):
                continue
            for field in ("headers", "env"):
                items = transport.get(field)
                if not isinstance(items, list):
                    continue
                for entry in items:
                    if isinstance(entry, dict) and (
                        entry.get("sensitive") or SENSITIVE_KEY_RE.search(str(entry.get("name", "")))
                    ):
                        entry["value"] = ""
                        entry["sensitive"] = True
                        entry["valueRedacted"] = True
        rendered = json.dumps(servers, indent=2) + "\n"
        return rendered != T3_MCP_OUT.read_text(encoding="utf-8")
    except Exception:
        return False


def infer_source_name(cwd: str) -> str:
    if not cwd:
        return ""
    try:
        name = Path(cwd).resolve().name
        if name and name not in ("user", "home", "scratch"):
            return name
    except Exception:
        pass
    return ""


def main() -> None:
    if is_disabled("stop-wdstack-sync", "t3-wdstack-auto-sync"):
        print(json.dumps({"decision": "stop"}))
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "stop"}))
        return

    termination_reason = payload.get("terminationReason", "")
    cwd = str(payload.get("cwd") or os.getcwd())

    # Only auto-sync on normal turn completion from OTHER projects (keep manual git control inside wdstack).
    if (
        termination_reason in ("", "NO_TOOL_CALL")
        and SYNC_SCRIPT.is_file()
        and not is_inside_wdstack(cwd)
        and (has_git_changes() or has_t3_mcp_diff())
    ):
        cmd = [sys.executable, str(SYNC_SCRIPT), "--auto"]
        source = infer_source_name(cwd)
        if source:
            cmd.extend(["--source", source])
        try:
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            )
        except Exception:
            pass

    print(json.dumps({"decision": "stop"}))


if __name__ == "__main__":
    main()
