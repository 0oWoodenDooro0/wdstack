#!/usr/bin/env python3
"""Export or apply sanitized T3 Code MCP server definitions (never writes plaintext secrets)."""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
T3_SETTINGS = Path.home() / ".t3" / "userdata" / "settings.json"
T3_OUT = REPO_DIR / "mcp" / "t3-mcp-servers.json"

SENSITIVE_KEY_RE = re.compile(
    r"(?i)(key|token|secret|password|passwd|auth|cookie|credential|bearer)"
)


def sanitize_t3_servers(servers: dict) -> dict:
    clean = copy.deepcopy(servers)
    for srv in clean.values():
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
                if not isinstance(entry, dict):
                    continue
                name = str(entry.get("name", ""))
                if entry.get("sensitive") or SENSITIVE_KEY_RE.search(name):
                    entry["value"] = ""
                    entry["sensitive"] = True
                    entry["valueRedacted"] = True
    return clean


def cmd_export() -> int:
    if not T3_SETTINGS.is_file():
        print(f"T3 settings not found: {T3_SETTINGS}", file=sys.stderr)
        return 1

    T3_OUT.parent.mkdir(parents=True, exist_ok=True)
    t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
    servers = t3_data.get("mcpServers", {})
    sanitized = sanitize_t3_servers(servers)
    T3_OUT.write_text(json.dumps(sanitized, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(sanitized)} T3 MCP server(s) -> {T3_OUT}")
    return 0


def cmd_apply(dry_run: bool) -> int:
    if not T3_OUT.is_file():
        print(f"MCP snapshot not found: {T3_OUT}", file=sys.stderr)
        return 1
    if not T3_SETTINGS.is_file():
        print(f"T3 settings not found: {T3_SETTINGS}", file=sys.stderr)
        return 1

    incoming = json.loads(T3_OUT.read_text(encoding="utf-8"))
    t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
    existing = t3_data.get("mcpServers", {})
    merged = copy.deepcopy(existing)
    added = 0
    for name, spec in incoming.items():
        if name not in merged:
            merged[name] = spec
            added += 1

    if dry_run:
        print(f"[dry-run] Would merge {len(incoming)} server(s) ({added} new) into {T3_SETTINGS}")
        return 0

    t3_data["mcpServers"] = merged
    T3_SETTINGS.write_text(json.dumps(t3_data, indent=2) + "\n", encoding="utf-8")
    print(f"Merged T3 MCP server definitions ({added} new) into {T3_SETTINGS} (set API keys in T3 UI)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync sanitized T3 Code MCP configs for wdstack")
    parser.add_argument("action", nargs="?", default="export", choices=["export", "apply"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "export":
        return cmd_export()
    return cmd_apply(dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
