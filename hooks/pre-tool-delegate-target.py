#!/usr/bin/env python3
"""Antigravity PreToolUse hook blocking delegate_task calls with missing/null target."""

from __future__ import annotations

import json
import os
import sys

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled


def extract_delegate_args(tool_name: str, args: dict) -> dict | None:
    if tool_name != "call_mcp_tool":
        return None
    if str(args.get("ServerName") or "") != "t3-code":
        return None
    mcp_tool = str(args.get("ToolName") or "")
    mcp_args = args.get("Arguments")
    if not isinstance(mcp_args, dict):
        return None
    if mcp_tool == "delegate_task":
        return mcp_args
    if mcp_tool == "tool_call" and str(mcp_args.get("name") or "") == "delegate_task":
        inner = mcp_args.get("arguments")
        return inner if isinstance(inner, dict) else {}
    return None


def main() -> None:
    if is_disabled("pre-tool-delegate-target", "t3-delegate-target-guard"):
        print(json.dumps({"decision": "allow"}))
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    tool_call = payload.get("toolCall") or {}
    name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        print(json.dumps({"decision": "allow"}))
        return

    delegate_args = extract_delegate_args(name, args)
    if delegate_args is None:
        print(json.dumps({"decision": "allow"}))
        return

    target = delegate_args.get("target")
    has_provider = isinstance(target, dict) and isinstance(target.get("providerInstanceId"), str) and bool(target["providerInstanceId"].strip())
    has_model = isinstance(target, dict) and isinstance(target.get("model"), str) and bool(target["model"].strip())
    if has_provider and has_model:
        print(json.dumps({"decision": "allow"}))
        return

    print(
        json.dumps(
            {
                "decision": "deny",
                "reason": (
                    "Blocked by pre-tool-delegate-target hook: delegate_task requires an explicit "
                    "target object with providerInstanceId and model (plus options) per delegation-routing.md; "
                    "do not pass target: null or omit target."
                ),
            }
        )
    )


if __name__ == "__main__":
    main()
