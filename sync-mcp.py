#!/usr/bin/env python3
"""Export or apply sanitized MCP server definitions (never writes plaintext secrets)."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
MCP_DIR = REPO_DIR / "mcp"
T3_SETTINGS = Path.home() / ".t3" / "userdata" / "settings.json"
AGY_MCP = Path.home() / ".gemini" / "config" / "mcp_config.json"

T3_OUT = MCP_DIR / "t3-mcp-servers.json"
AGY_OUT = MCP_DIR / "antigravity-mcp.json"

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


def sanitize_agy_mcp(data: dict) -> dict:
    clean = copy.deepcopy(data)
    servers = clean.get("mcpServers")
    if isinstance(servers, dict):
        for srv in servers.values():
            if not isinstance(srv, dict):
                continue
            for field in ("env", "headers"):
                mapping = srv.get(field)
                if isinstance(mapping, dict):
                    for k, v in list(mapping.items()):
                        if SENSITIVE_KEY_RE.search(str(k)) and isinstance(v, str) and v:
                            mapping[k] = "<SET_LOCALLY>"
    return clean


def cmd_export() -> int:
    MCP_DIR.mkdir(parents=True, exist_ok=True)

    if T3_SETTINGS.is_file():
        t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
        servers = t3_data.get("mcpServers", {})
        sanitized = sanitize_t3_servers(servers)
        T3_OUT.write_text(json.dumps(sanitized, indent=2) + "\n", encoding="utf-8")
        print(f"Exported {len(sanitized)} T3 MCP server(s) -> {T3_OUT}")
    else:
        print(f"Skipped T3 export (not found: {T3_SETTINGS})", file=sys.stderr)

    if AGY_MCP.is_file():
        agy_data = json.loads(AGY_MCP.read_text(encoding="utf-8"))
        sanitized_agy = sanitize_agy_mcp(agy_data)
        AGY_OUT.write_text(json.dumps(sanitized_agy, indent=2) + "\n", encoding="utf-8")
        count = len(sanitized_agy.get("mcpServers", {}))
        print(f"Exported {count} Antigravity MCP server(s) -> {AGY_OUT}")
    else:
        print(f"Skipped Antigravity export (not found: {AGY_MCP})", file=sys.stderr)

    return 0


def cmd_apply(dry_run: bool) -> int:
    if T3_OUT.is_file():
        incoming = json.loads(T3_OUT.read_text(encoding="utf-8"))
        if T3_SETTINGS.is_file():
            t3_data = json.loads(T3_SETTINGS.read_text(encoding="utf-8"))
            existing = t3_data.get("mcpServers", {})
            merged = copy.deepcopy(existing)
            for name, spec in incoming.items():
                if name not in merged:
                    merged[name] = spec
            t3_data["mcpServers"] = merged
            if dry_run:
                print(f"[dry-run] Would merge {len(incoming)} server(s) into {T3_SETTINGS}")
            else:
                T3_SETTINGS.write_text(json.dumps(t3_data, indent=2) + "\n", encoding="utf-8")
                print(f"Merged MCP server definitions into {T3_SETTINGS} (set API keys in T3 UI)")
        else:
            print(f"Skipped T3 apply (not found: {T3_SETTINGS})", file=sys.stderr)

    if AGY_OUT.is_file():
        if dry_run:
            print(f"[dry-run] Would ensure {AGY_MCP} exists from {AGY_OUT}")
        elif not AGY_MCP.exists():
            AGY_MCP.parent.mkdir(parents=True, exist_ok=True)
            AGY_MCP.write_text(AGY_OUT.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"Initialized {AGY_MCP} from {AGY_OUT}")
        else:
            print(f"Preserved existing {AGY_MCP} (copy manually if you want to overwrite)")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync sanitized MCP configs for wdstack")
    parser.add_argument("action", nargs="?", default="export", choices=["export", "apply"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "export":
        return cmd_export()
    return cmd_apply(dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
